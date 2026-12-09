"""Multi-platform publishing adapters, metadata exporter, and idempotent PublishLedger.

Supports:
  - DifusionAPIPublisher (100% native ApiDifusion v1 client for /reglas, /publicaciones, /posts)
  - YouTubeDataAPIPublisher (official YouTube Data API v3 resumable upload fallback)
  - MetaGraphAPIPublisher (official Meta Graph API Facebook Reels upload fallback)
  - PublishLedger (prevents duplicate uploads across automated daily runs)
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import requests


TZ_GUAYAQUIL = timezone(timedelta(hours=-5))
ACTIVE_DIFFUSION_STATUSES = {"pendiente", "subiendo", "reintento", "programado", "scheduled"}


def load_dotenv(env_path: Path) -> dict[str, str]:
    """UTF-8 BOM-safe .env loader (never logs or echoes values; preserves existing OS env vars)."""
    loaded: dict[str, str] = {}
    if not env_path.exists():
        return loaded
    for raw_line in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip().lstrip("\ufeff")
        val = val.strip().strip('"').strip("'")
        loaded[key] = val
        if key not in os.environ:
            os.environ[key] = val
    return loaded


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _trim_tags_json(tags: list[str], max_joined_len: int = 450) -> str:
    """Return JSON array string of tags trimmed so ','.join(tags) <= max_joined_len chars."""
    kept: list[str] = []
    for raw_t in tags:
        t = str(raw_t).strip()
        if not t:
            continue
        candidate = kept + [t]
        if len(",".join(candidate)) <= max_joined_len:
            kept.append(t)
        else:
            break
    return json.dumps(kept, ensure_ascii=False)


def _parse_api_datetime(val: Any) -> datetime | None:
    """Parse ISO-8601 or epoch timestamps from ApiDifusion into UTC-05:00 (America/Guayaquil)."""
    if val is None:
        return None
    if isinstance(val, (int, float)):
        ts = float(val) / 1000.0 if float(val) > 1e12 else float(val)
        return datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(TZ_GUAYAQUIL)
    if isinstance(val, str):
        s = val.strip()
        if not s:
            return None
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        try:
            dt = datetime.fromisoformat(s)
        except ValueError:
            return None
        if dt.tzinfo is None:
            return dt.replace(tzinfo=TZ_GUAYAQUIL)
        return dt.astimezone(TZ_GUAYAQUIL)
    return None


# ---------------------------------------------------------------------------
# Metadata & Ready-to-Post Copy Exporter
# ---------------------------------------------------------------------------

def export_metadata(
    episode: dict[str, Any],
    episode_dir: Path,
    config: dict[str, Any],
    duration_sec: float,
    video_path: Path,
    thumbnail_path: Path,
) -> dict[str, Any]:
    """Generate metadata.json and human-ready post_copy.txt with deep calculator URL & disclosures."""
    lang = episode["lang"]
    seo = episode["seo"]

    # Prefer episode-specific deep calculator URL; fallback to .env or generic brand landing URL
    env_url_key = f"WATTRATIO_CTA_URL_{lang.upper()}"
    cta_url = (
        episode.get("cta_url")
        or os.environ.get(env_url_key)
        or config["brand"]["cta_urls"][lang]
    )
    disclosure = config["disclosures"][lang]

    # Always prefer thumbnail.jpg (<1.5 MB) for ApiDifusion MINIATURA_MAX compliance
    jpg_candidate = thumbnail_path.with_suffix(".jpg")
    if thumbnail_path.suffix.lower() != ".jpg" and jpg_candidate.exists():
        thumbnail_path = jpg_candidate

    if lang == "es":
        calc_block = f"Calculadora gratuita WattRatio:\n{cta_url}"
    else:
        calc_block = f"Free WattRatio Calculator:\n{cta_url}"

    pinned_comment = (
        f"{seo['pinned_comment_cta']}\n"
        f"{cta_url}\n\n"
        f"{disclosure}"
    )

    description = (
        f"{seo['description_intro']}\n\n"
        f"{calc_block}\n\n"
        f"{seo['hashtags']}\n\n"
        f"---\n"
        f"{disclosure}"
    )

    metadata = {
        "episode_id": episode["id"],
        "lang": lang,
        "category": episode.get("category", ""),
        "title": seo["youtube_title"],
        "short_title": episode["short_title"],
        "description": description,
        "pinned_comment": pinned_comment,
        "tags": seo["tags"],
        "hashtags": seo["hashtags"],
        "cta_url": cta_url,
        "disclosure": disclosure,
        "duration_sec": round(duration_sec, 2),
        "video_path": str(video_path),
        "thumbnail_path": str(thumbnail_path),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }

    (episode_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    post_copy = f"""====================================================================
WATTRATIO VIDEO STUDIO — READY-TO-PUBLISH PACKAGE
Episode ID : {episode['id']} ({lang.upper()})
Duration   : {duration_sec:.2f}s (1080x1920 9:16 30fps)
Video File : {video_path}
Thumbnail  : {thumbnail_path}
Calculator : {cta_url}
====================================================================

[TITLE — YouTube Shorts / Facebook Reels]
{seo['youtube_title']}

[DESCRIPTION]
{description}

[PINNED COMMENT]
{pinned_comment}

[TAGS]
{", ".join(seo['tags'])}
"""
    (episode_dir / "post_copy.txt").write_text(post_copy, encoding="utf-8")
    return metadata


# ---------------------------------------------------------------------------
# Idempotent Publish Ledger
# ---------------------------------------------------------------------------

class PublishLedger:
    """Tracks generated and published videos/carousels to prevent duplicate uploads."""

    def __init__(self, ledger_path: Path) -> None:
        self.ledger_path = ledger_path
        self.data: dict[str, Any] = self._load()

    def _load(self) -> dict[str, Any]:
        if self.ledger_path.exists():
            return json.loads(self.ledger_path.read_text(encoding="utf-8"))
        return {"episodes": {}}

    def save(self) -> None:
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        self.ledger_path.write_text(
            json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def record_generated(
        self,
        episode_id: str,
        lang: str,
        video_path: Path,
        thumbnail_path: Path,
        duration_sec: float,
    ) -> None:
        ep = self.data["episodes"].setdefault(episode_id, {"published": {}})
        ep.update({
            "episode_id": episode_id,
            "lang": lang,
            "video_path": str(video_path),
            "thumbnail_path": str(thumbnail_path),
            "duration_sec": round(duration_sec, 2),
            "sha256": file_sha256(video_path),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        })
        self.save()

    def is_published(self, episode_id: str, target_key: str) -> bool:
        ep = self.data["episodes"].get(episode_id, {})
        pub = ep.get("published", {})
        return bool(pub.get(target_key, {}).get("success"))

    def record_published(
        self,
        episode_id: str,
        target_key: str,
        response_summary: dict[str, Any],
    ) -> None:
        ep = self.data["episodes"].setdefault(episode_id, {"published": {}})
        ep.setdefault("published", {})[target_key] = {
            "success": True,
            "published_at": datetime.now(timezone.utc).isoformat(),
            "response": response_summary,
        }
        self.save()


# ---------------------------------------------------------------------------
# Publisher 1: Native ApiDifusion v1 Client (Primary)
# ---------------------------------------------------------------------------

class DifusionAPIPublisher:
    """Native ApiDifusion v1 publisher (/reglas, /destinos/{id}/programados, /publicaciones, /posts)."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.cfg = config.get("publisher", {}).get("difusion_api", {})
        raw_url = os.environ.get("DIFUSION_API_URL", "").strip()
        if not raw_url or "tu-difusion.example" in raw_url:
            raw_url = "http://192.168.0.250:8020/v1"
        raw_url = raw_url.rstrip("/")
        if raw_url.endswith("/publish"):
            raw_url = raw_url[: -len("/publish")]
        self.base_url = raw_url

        self.api_key = os.environ.get("DIFUSION_API_KEY", "").strip()

        # Target destination IDs (Alex Rivers default for EN Facebook; ES disabled unless explicitly set)
        if "FACEBOOK_DESTINO_EN" in os.environ:
            self.fb_destino_en = os.environ["FACEBOOK_DESTINO_EN"].strip()
        else:
            self.fb_destino_en = "fb-1321188101070797"

        self.yt_destino_en = os.environ.get("YOUTUBE_DESTINO_EN", "").strip()
        self.fb_destino_es = os.environ.get("FACEBOOK_DESTINO_ES", "").strip()
        self.yt_destino_es = os.environ.get("YOUTUBE_DESTINO_ES", "").strip()
        self.timeout = int(self.cfg.get("timeout_sec", 120))

        # Batch session caches so multiple episodes scheduled in a single run space out properly
        self._reglas_cache: dict[str, Any] | None = None
        self._remote_slots_cache: dict[str, list[datetime]] = {}
        self._allocated_video_slots: dict[str, list[datetime]] = {}
        self._allocated_post_slots: dict[str, list[datetime]] = {}

    def _has_valid_api_key(self) -> bool:
        return bool(self.api_key) and "your_difusion_api_key" not in self.api_key

    def _auth_headers(self) -> dict[str, str]:
        if self._has_valid_api_key():
            return {"Authorization": f"Bearer {self.api_key}"}
        return {}

    def _targets_for_lang(self, lang: str) -> list[tuple[str, str]]:
        targets: list[tuple[str, str]] = []
        if lang == "es":
            if self.fb_destino_es:
                targets.append(("facebook", self.fb_destino_es))
            if self.yt_destino_es:
                targets.append(("youtube", self.yt_destino_es))
        else:
            if self.fb_destino_en:
                targets.append(("facebook", self.fb_destino_en))
            if self.yt_destino_en:
                targets.append(("youtube", self.yt_destino_en))
        return targets

    def _fb_destino_for_lang(self, lang: str) -> str:
        return self.fb_destino_es if lang == "es" else self.fb_destino_en

    def _fetch_reglas(self) -> dict[str, Any]:
        if self._reglas_cache is not None:
            return self._reglas_cache
        fallback = {
            "margenes": {
                "youtube": {"minMinutos": 30, "maxMinutos": None},
                "facebook": {"minMinutos": 10, "maxMinutos": 43200},
            },
            "maxPorDiaPorCanal": 2,
            "separacionMinMinutos": 120,
            "zonaHoraria": "America/Guayaquil",
        }
        try:
            resp = requests.get(
                f"{self.base_url}/reglas",
                headers=self._auth_headers(),
                timeout=15,
            )
            if resp.ok:
                self._reglas_cache = resp.json()
                return self._reglas_cache
        except requests.RequestException:
            pass
        self._reglas_cache = fallback
        return fallback

    def _fetch_remote_scheduled_slots(self, destino: str) -> list[datetime]:
        if destino in self._remote_slots_cache:
            return self._remote_slots_cache[destino]

        collected: list[datetime] = []
        headers = self._auth_headers()

        def _add_dt(dt_obj: datetime | None) -> None:
            if dt_obj is None:
                return
            for existing in collected:
                if abs((existing - dt_obj).total_seconds()) < 60:
                    return
            collected.append(dt_obj)

        # 1) GET /destinos/{destino}/programados
        try:
            r_prog = requests.get(
                f"{self.base_url}/destinos/{destino}/programados",
                headers=headers,
                timeout=15,
            )
            if r_prog.ok:
                body = r_prog.json()
                items = body.get("programados", []) if isinstance(body, dict) else body
                if isinstance(items, list):
                    for item in items:
                        if not isinstance(item, dict):
                            continue
                        st = str(item.get("estado") or item.get("status") or "").strip().lower()
                        if st and st not in ACTIVE_DIFFUSION_STATUSES:
                            continue
                        raw_ts = (
                            item.get("publicarEn")
                            or item.get("programadoPara")
                            or item.get("scheduled_publish_time")
                            or item.get("fecha")
                        )
                        _add_dt(_parse_api_datetime(raw_ts))
        except requests.RequestException:
            pass

        # 2) GET /publicaciones?destino={destino}
        try:
            r_pubs = requests.get(
                f"{self.base_url}/publicaciones",
                params={"destino": destino},
                headers=headers,
                timeout=15,
            )
            if r_pubs.ok:
                body = r_pubs.json()
                items = body.get("publicaciones", []) if isinstance(body, dict) else body
                if isinstance(items, list):
                    for item in items:
                        if not isinstance(item, dict):
                            continue
                        st = str(item.get("estado") or item.get("status") or "").strip().lower()
                        if st not in ACTIVE_DIFFUSION_STATUSES:
                            continue
                        raw_ts = item.get("publicarEn") or item.get("programadoPara")
                        _add_dt(_parse_api_datetime(raw_ts))
        except requests.RequestException:
            pass

        self._remote_slots_cache[destino] = collected
        return collected

    def find_next_slot(
        self,
        destino: str,
        red: str,
        min_offset_minutes: int | None = None,
        is_carousel: bool = False,
    ) -> str:
        """Choose next compliant prime-time UTC-05:00 slot honoring /reglas & active schedules."""
        reglas = self._fetch_reglas()
        max_por_dia = int(reglas.get("maxPorDiaPorCanal", 2))
        sep_min = int(reglas.get("separacionMinMinutos", 120))

        red_cfg = reglas.get("margenes", {}).get(red, {})
        red_min = int(red_cfg.get("minMinutos") or (30 if red == "youtube" else 10))
        red_max = red_cfg.get("maxMinutos")

        effective_offset = max(red_min + 20, 35)
        if min_offset_minutes is not None:
            effective_offset = max(effective_offset, int(min_offset_minutes))

        now_utc5 = datetime.now(TZ_GUAYAQUIL)
        earliest_dt = now_utc5 + timedelta(minutes=effective_offset)

        remote_slots = self._fetch_remote_scheduled_slots(destino)

        if is_carousel:
            # Carousels use 15:30:00-05:00 prime-time slot (midday gap between 12:30 & 19:00 videos)
            allocated_posts = self._allocated_post_slots.setdefault(destino, [])
            for day_offset in range(0, 29):
                cand_date = now_utc5.date() + timedelta(days=day_offset)
                cand_dt = datetime(
                    cand_date.year, cand_date.month, cand_date.day, 15, 30, 0, tzinfo=TZ_GUAYAQUIL
                )
                if cand_dt < earliest_dt:
                    continue
                if red_max is not None and (cand_dt - now_utc5).total_seconds() / 60.0 > (int(red_max) - 30):
                    break
                if any(abs((cand_dt - p).total_seconds()) / 60.0 < 120 for p in allocated_posts):
                    continue
                allocated_posts.append(cand_dt)
                return cand_dt.isoformat(timespec="seconds")

            fallback_dt = (earliest_dt + timedelta(minutes=5)).replace(second=0, microsecond=0)
            allocated_posts.append(fallback_dt)
            return fallback_dt.isoformat(timespec="seconds")

        # Videos use 12:30:00-05:00 and 19:00:00-05:00 prime-time slots
        allocated_videos = self._allocated_video_slots.setdefault(destino, [])
        all_video_slots = list(remote_slots) + list(allocated_videos)
        required_sep = sep_min + 10  # >= 130 minutes

        for day_offset in range(0, 29):
            cand_date = now_utc5.date() + timedelta(days=day_offset)
            count_on_date = sum(
                1 for dt in all_video_slots if dt.astimezone(TZ_GUAYAQUIL).date() == cand_date
            )
            if count_on_date >= max_por_dia:
                continue

            for hh, mm in ((12, 30), (19, 0)):
                cand_dt = datetime(
                    cand_date.year, cand_date.month, cand_date.day, hh, mm, 0, tzinfo=TZ_GUAYAQUIL
                )
                if cand_dt < earliest_dt:
                    continue
                if red_max is not None and (cand_dt - now_utc5).total_seconds() / 60.0 > (int(red_max) - 30):
                    continue

                count_on_date = sum(
                    1 for dt in all_video_slots if dt.astimezone(TZ_GUAYAQUIL).date() == cand_date
                )
                if count_on_date >= max_por_dia:
                    break

                too_close = any(
                    abs((cand_dt - existing).total_seconds()) / 60.0 < required_sep
                    for existing in all_video_slots
                )
                if too_close:
                    continue

                allocated_videos.append(cand_dt)
                return cand_dt.isoformat(timespec="seconds")

        raise RuntimeError(f"Could not find an available compliant slot within 29 days for {destino}.")

    def publish(
        self,
        metadata: dict[str, Any],
        ledger: PublishLedger,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        """Publish (or live-simulate via simular='true' when dry_run=True) video to ApiDifusion v1."""
        ep_id = metadata["episode_id"]
        lang = metadata["lang"]
        targets = self._targets_for_lang(lang)

        if not targets:
            return {
                "status": "skipped_no_destination",
                "episode_id": ep_id,
                "lang": lang,
            }

        video_path = Path(metadata["video_path"])
        thumb_path = Path(metadata["thumbnail_path"])
        if thumb_path.suffix.lower() != ".jpg" and thumb_path.with_suffix(".jpg").exists():
            thumb_path = thumb_path.with_suffix(".jpg")

        target_results: list[dict[str, Any]] = []

        for red, destino in targets:
            target_key = f"difusion_{destino}"
            if not dry_run and ledger.is_published(ep_id, target_key):
                target_results.append({
                    "status": "skipped",
                    "reason": "already_published",
                    "destino": destino,
                    "red": red,
                })
                continue

            publicar_en = self.find_next_slot(destino, red, is_carousel=False)
            referencia = f"wattratio-{ep_id}" if red == "facebook" else f"wattratio-{ep_id}-{red}"

            form_data = {
                "destino": destino,
                "red": red,
                "titulo": metadata["title"][:240],
                "descripcion": metadata["description"][:4900],
                "tags": _trim_tags_json(metadata.get("tags", []), max_joined_len=450),
                "publicarEn": publicar_en,
                "idioma": lang,
                "referencia": referencia,
                "simular": "true" if dry_run else "false",
            }

            if dry_run and not self._has_valid_api_key():
                target_results.append({
                    "status": "dry_run_offline",
                    "destino": destino,
                    "red": red,
                    "publicarEn": publicar_en,
                    "payload": form_data,
                })
                continue

            if not self._has_valid_api_key():
                raise RuntimeError(
                    "Missing DIFUSION_API_KEY in .env. Configure ApiDifusion credentials before publishing."
                )

            thumb_mime = "image/jpeg" if thumb_path.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
            with video_path.open("rb") as vf, thumb_path.open("rb") as tf:
                files = {
                    "archivo": (video_path.name, vf, "video/mp4"),
                    "miniatura": (thumb_path.name, tf, thumb_mime),
                }
                resp = requests.post(
                    f"{self.base_url}/publicaciones",
                    data=form_data,
                    files=files,
                    headers=self._auth_headers(),
                    timeout=self.timeout,
                )

            if not resp.ok:
                safe_err = resp.text[:600]
                raise RuntimeError(
                    f"ApiDifusion POST /publicaciones failed for {ep_id} ({destino}) "
                    f"with HTTP {resp.status_code}: {safe_err}"
                )

            res_body = resp.json()
            if dry_run:
                # Live simulation verified against ApiDifusion v1; do NOT record in PublishLedger
                target_results.append({
                    "status": "simulated",
                    "simulado": bool(res_body.get("simulado")),
                    "destino": destino,
                    "red": red,
                    "publicarEn": publicar_en,
                    "http_status": resp.status_code,
                    "response": res_body,
                })
            else:
                ledger.record_published(
                    ep_id,
                    target_key,
                    {
                        "http_status": resp.status_code,
                        "destino": destino,
                        "red": red,
                        "publicarEn": publicar_en,
                        "body": res_body,
                    },
                )
                target_results.append({
                    "status": "published",
                    "destino": destino,
                    "red": red,
                    "publicarEn": publicar_en,
                    "http_status": resp.status_code,
                    "response": res_body,
                })

        statuses = {t["status"] for t in target_results}
        if "published" in statuses:
            overall = "published"
        elif "simulated" in statuses:
            overall = "simulated"
        elif "dry_run_offline" in statuses:
            overall = "dry_run_offline"
        else:
            overall = "skipped"

        return {
            "status": overall,
            "episode_id": ep_id,
            "lang": lang,
            "targets": target_results,
        }

    def publish_carousel(
        self,
        carousel_meta: dict[str, Any],
        ledger: PublishLedger,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        """Publish 4:5 multi-image Facebook carousel to POST {base}/posts (safe local preview on dry_run)."""
        ep_id = carousel_meta["episode_id"]
        lang = carousel_meta["lang"]
        destino = self._fb_destino_for_lang(lang)

        if not destino:
            return {
                "status": "skipped_no_destination",
                "episode_id": ep_id,
                "lang": lang,
            }

        target_key = f"difusion_carousel_{destino}"
        if not dry_run and ledger.is_published(ep_id, target_key):
            return {
                "status": "skipped",
                "reason": "already_published",
                "episode_id": ep_id,
                "destino": destino,
            }

        slide_paths = [Path(p) for p in carousel_meta.get("slides", [])]
        if not (2 <= len(slide_paths) <= 10):
            raise ValueError(f"Carousel for {ep_id} requires 2..10 images; got {len(slide_paths)}.")
        for p in slide_paths:
            if not p.exists():
                raise FileNotFoundError(f"Carousel slide missing: {p}")

        publicar_en = self.find_next_slot(
            destino, "facebook", min_offset_minutes=35, is_carousel=True
        )
        form_data = {
            "destino": destino,
            "tipo": "carrusel",
            "texto": carousel_meta["texto"][:8000],
            "publicarEn": publicar_en,
        }

        # IMPORTANT: EsquemaPost (/v1/posts) does NOT have a `simular` flag!
        # Never call POST /v1/posts during dry_run so we never post prematurely.
        if dry_run:
            return {
                "status": "dry_run_preview",
                "episode_id": ep_id,
                "lang": lang,
                "destino": destino,
                "publicarEn": publicar_en,
                "endpoint": f"{self.base_url}/posts",
                "slide_count": len(slide_paths),
                "texto_chars": len(form_data["texto"]),
                "cta_url": carousel_meta.get("cta_url", ""),
                "slides": [str(p) for p in slide_paths],
            }

        if not self._has_valid_api_key():
            raise RuntimeError(
                "Missing DIFUSION_API_KEY in .env. Configure ApiDifusion credentials before publishing carousels."
            )

        with contextlib.ExitStack() as stack:
            files = [
                ("imagenes", (p.name, stack.enter_context(p.open("rb")), "image/jpeg"))
                for p in slide_paths
            ]
            resp = requests.post(
                f"{self.base_url}/posts",
                data=form_data,
                files=files,
                headers=self._auth_headers(),
                timeout=self.timeout,
            )

        if not resp.ok:
            safe_err = resp.text[:600]
            raise RuntimeError(
                f"ApiDifusion POST /posts failed for {ep_id} ({destino}) "
                f"with HTTP {resp.status_code}: {safe_err}"
            )

        res_body = resp.json()
        ledger.record_published(
            ep_id,
            target_key,
            {
                "http_status": resp.status_code,
                "destino": destino,
                "tipo": "carrusel",
                "publicarEn": publicar_en,
                "body": res_body,
            },
        )
        return {
            "status": "published",
            "episode_id": ep_id,
            "lang": lang,
            "destino": destino,
            "publicarEn": publicar_en,
            "http_status": resp.status_code,
            "response": res_body,
        }


# ---------------------------------------------------------------------------
# Publisher 2: Official YouTube Data API v3 Adapter (Fallback)
# ---------------------------------------------------------------------------

class YouTubeDataAPIPublisher:
    """Official YouTube Data API v3 resumable upload adapter (Shorts-compatible)."""

    UPLOAD_ENDPOINT = "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status"

    def __init__(self) -> None:
        self.access_token = os.environ.get("YOUTUBE_ACCESS_TOKEN", "").strip()

    def publish(
        self,
        metadata: dict[str, Any],
        ledger: PublishLedger,
        privacy_status: str = "public",
        dry_run: bool = False,
    ) -> dict[str, Any]:
        ep_id = metadata["episode_id"]
        target_key = "youtube_official"

        if ledger.is_published(ep_id, target_key):
            return {"status": "skipped", "reason": "already_published", "episode_id": ep_id}

        body = {
            "snippet": {
                "title": metadata["title"][:100],
                "description": metadata["description"],
                "tags": metadata["tags"],
                "categoryId": "27",
                "defaultLanguage": metadata["lang"],
            },
            "status": {
                "privacyStatus": privacy_status,
                "selfDeclaredMadeForKids": False,
            },
        }

        if dry_run:
            return {"status": "dry_run", "provider": target_key, "body": body}

        if not self.access_token:
            raise RuntimeError("Missing YOUTUBE_ACCESS_TOKEN in .env for official YouTube upload.")

        video_path = Path(metadata["video_path"])
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "video/mp4",
            "X-Upload-Content-Length": str(video_path.stat().st_size),
        }
        init_resp = requests.post(self.UPLOAD_ENDPOINT, headers=headers, json=body, timeout=60)
        init_resp.raise_for_status()
        upload_url = init_resp.headers["Location"]

        with video_path.open("rb") as vf:
            up_resp = requests.put(
                upload_url,
                headers={"Content-Type": "video/mp4"},
                data=vf,
                timeout=300,
            )
        up_resp.raise_for_status()
        result = up_resp.json()
        ledger.record_published(ep_id, target_key, {"video_id": result.get("id")})
        return {"status": "published", "episode_id": ep_id, "video_id": result.get("id")}


# ---------------------------------------------------------------------------
# Publisher 3: Official Meta Graph API Adapter for Facebook Reels (Fallback)
# ---------------------------------------------------------------------------

class MetaGraphAPIPublisher:
    """Official Meta Graph API Facebook Page Reels 3-step upload adapter."""

    def __init__(self) -> None:
        self.api_version = os.environ.get("META_GRAPH_API_VERSION", "v21.0").strip()
        self.tokens = {
            "en": os.environ.get("META_PAGE_ACCESS_TOKEN_EN", "").strip(),
            "es": os.environ.get("META_PAGE_ACCESS_TOKEN_ES", "").strip(),
        }
        self.page_ids = {
            "en": os.environ.get("FACEBOOK_PAGE_ID_EN", "").strip(),
            "es": os.environ.get("FACEBOOK_PAGE_ID_ES", "").strip(),
        }

    def publish(
        self,
        metadata: dict[str, Any],
        ledger: PublishLedger,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        ep_id = metadata["episode_id"]
        lang = metadata["lang"]
        target_key = f"facebook_reels_{lang}"

        if ledger.is_published(ep_id, target_key):
            return {"status": "skipped", "reason": "already_published", "episode_id": ep_id}

        page_id = self.page_ids.get(lang, "")
        token = self.tokens.get(lang, "")

        if dry_run:
            return {
                "status": "dry_run",
                "provider": target_key,
                "page_id": page_id or "(not set)",
                "description": metadata["description"],
            }

        if not page_id or not token:
            raise RuntimeError(
                f"Missing FACEBOOK_PAGE_ID_{lang.upper()} or META_PAGE_ACCESS_TOKEN_{lang.upper()} in .env."
            )

        base = f"https://graph.facebook.com/{self.api_version}/{page_id}/video_reels"
        r1 = requests.post(
            base,
            params={"access_token": token},
            json={"upload_phase": "start"},
            timeout=60,
        )
        r1.raise_for_status()
        init_data = r1.json()
        video_id = init_data["video_id"]
        upload_url = init_data["upload_url"]

        video_path = Path(metadata["video_path"])
        file_size = video_path.stat().st_size
        with video_path.open("rb") as vf:
            r2 = requests.post(
                upload_url,
                headers={
                    "Authorization": f"OAuth {token}",
                    "offset": "0",
                    "file_size": str(file_size),
                },
                data=vf,
                timeout=300,
            )
        r2.raise_for_status()

        r3 = requests.post(
            base,
            params={
                "access_token": token,
                "video_id": video_id,
                "upload_phase": "finish",
                "video_state": "PUBLISHED",
                "description": metadata["description"],
                "title": metadata["title"],
            },
            timeout=60,
        )
        r3.raise_for_status()
        res = r3.json()
        ledger.record_published(ep_id, target_key, {"video_id": video_id, "result": res})
        return {"status": "published", "episode_id": ep_id, "video_id": video_id}
