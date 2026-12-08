"""Multi-platform publishing adapters, metadata exporter, and idempotent PublishLedger.

Supports:
  - DifusionAPIPublisher (generic REST uploader for the user's API de difusion)
  - YouTubeDataAPIPublisher (official YouTube Data API v3 resumable upload adapter)
  - MetaGraphAPIPublisher (official Meta Graph API Facebook Reels upload adapter)
  - PublishLedger (prevents duplicate uploads across automated daily cron runs)
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests


def load_dotenv(env_path: Path) -> dict[str, str]:
    """Lightweight .env loader (does not overwrite already-set OS environment vars)."""
    loaded: dict[str, str] = {}
    if not env_path.exists():
        return loaded
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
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
    """Generate metadata.json and human-ready post_copy.txt with mandatory disclosures."""
    lang = episode["lang"]
    seo = episode["seo"]

    # Allow domain override via .env without touching studio_config.json
    env_url_key = f"WATTRATIO_CTA_URL_{lang.upper()}"
    cta_url = os.environ.get(env_url_key) or config["brand"]["cta_urls"][lang]
    disclosure = config["disclosures"][lang]

    if lang == "es":
        calc_block = f"Calculadora gratuita WattRatio:\n{cta_url}"
        pinned_comment = (
            f"{seo['pinned_comment_cta']}\n"
            f"{cta_url}\n\n"
            f"{disclosure}"
        )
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
    """Tracks generated and published videos to prevent duplicate uploads."""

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
# Publisher 1: Generic API de Difusion (Primary)
# ---------------------------------------------------------------------------

class DifusionAPIPublisher:
    """Extensible REST uploader configured via .env for the user's API de difusion."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.cfg = config.get("publisher", {}).get("difusion_api", {})
        self.api_url = os.environ.get("DIFUSION_API_URL", "").strip()
        self.api_key = os.environ.get("DIFUSION_API_KEY", "").strip()
        self.upload_mode = os.environ.get("DIFUSION_UPLOAD_MODE", "multipart").strip().lower()
        self.yt_channel_id = os.environ.get("YOUTUBE_CHANNEL_ID", "").strip()
        self.fb_page_en = os.environ.get("FACEBOOK_PAGE_ID_EN", "").strip()
        self.fb_page_es = os.environ.get("FACEBOOK_PAGE_ID_ES", "").strip()
        self.timeout = int(self.cfg.get("timeout_sec", 120))

    def _fb_page_for_lang(self, lang: str) -> str:
        return self.fb_page_es if lang == "es" else self.fb_page_en

    def publish(
        self,
        metadata: dict[str, Any],
        ledger: PublishLedger,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        ep_id = metadata["episode_id"]
        target_key = "difusion_api"

        if ledger.is_published(ep_id, target_key):
            return {"status": "skipped", "reason": "already_published", "episode_id": ep_id}

        mapping = self.cfg.get("payload_mapping", {})
        lang = metadata["lang"]
        payload = {
            mapping.get("title_field", "title"): metadata["title"],
            mapping.get("description_field", "description"): metadata["description"],
            mapping.get("tags_field", "tags"): metadata["tags"],
            mapping.get("pinned_comment_field", "pinned_comment"): metadata["pinned_comment"],
            mapping.get("platforms_field", "platforms"): ["youtube_shorts", "facebook_reels"],
            mapping.get("youtube_channel_field", "youtube_channel_id"): self.yt_channel_id,
            mapping.get("facebook_page_field", "facebook_page_id"): self._fb_page_for_lang(lang),
            "episode_id": ep_id,
            "lang": lang,
        }

        if dry_run:
            return {
                "status": "dry_run",
                "endpoint": self.api_url or "(DIFUSION_API_URL not set)",
                "upload_mode": self.upload_mode,
                "payload": payload,
                "video_path": metadata["video_path"],
                "thumbnail_path": metadata["thumbnail_path"],
            }

        if not self.api_url or not self.api_key or "your_difusion_api_key" in self.api_key:
            raise RuntimeError(
                "Missing DIFUSION_API_URL or DIFUSION_API_KEY in .env. "
                "Copy .env.example to .env and configure your API de difusion credentials."
            )

        headers = {"Authorization": f"Bearer {self.api_key}"}
        video_path = Path(metadata["video_path"])
        thumb_path = Path(metadata["thumbnail_path"])

        if self.upload_mode == "json":
            payload["video_path"] = str(video_path)
            payload["thumbnail_path"] = str(thumb_path)
            resp = requests.post(self.api_url, json=payload, headers=headers, timeout=self.timeout)
        else:
            form_data = {
                k: (json.dumps(v) if isinstance(v, (list, dict)) else str(v))
                for k, v in payload.items()
            }
            with video_path.open("rb") as vf, thumb_path.open("rb") as tf:
                files = {
                    mapping.get("video_file_field", "video"): (video_path.name, vf, "video/mp4"),
                    mapping.get("thumbnail_file_field", "thumbnail"): (thumb_path.name, tf, "image/png"),
                }
                resp = requests.post(
                    self.api_url, data=form_data, files=files, headers=headers, timeout=self.timeout
                )

        resp.raise_for_status()
        try:
            res_body = resp.json()
        except ValueError:
            res_body = {"text": resp.text[:500]}

        ledger.record_published(ep_id, target_key, {"http_status": resp.status_code, "body": res_body})
        return {"status": "published", "episode_id": ep_id, "response": res_body}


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
                "categoryId": "27",  # Education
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
        # Step 1: Initialize upload session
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

        # Step 2: Upload binary MP4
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

        # Step 3: Publish Reel with title & description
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
