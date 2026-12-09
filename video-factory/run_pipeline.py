"""WattRatio Video Studio — End-to-End Automated Production & Native ApiDifusion v1 CLI.

Examples:
    python run_pipeline.py --all --force --build-carousels --extract-previews --publish --dry-run
    python run_pipeline.py --lang en --publish --publish-carousels
    python run_pipeline.py --episodes en_01_space_heater --force --build-carousels
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.audio_mixer import mix_episode_audio
from src.carousel_generator import WattRatioCarouselGenerator
from src.publisher import (
    DifusionAPIPublisher,
    MetaGraphAPIPublisher,
    PublishLedger,
    YouTubeDataAPIPublisher,
    export_metadata,
    load_dotenv,
)
from src.tts_and_captions import generate_tts_and_captions
from src.visual_renderer import WattRatioRenderer


def verify_mp4_ffprobe(mp4_path: Path) -> dict[str, Any]:
    """Run ffprobe to verify resolution, codecs, fps, duration, and file size."""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(mp4_path),
    ]
    raw = subprocess.check_output(cmd, text=True)
    info = json.loads(raw)

    v_stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)
    fmt = info.get("format", {})

    duration = float(fmt.get("duration", 0.0))
    size_bytes = int(fmt.get("size", mp4_path.stat().st_size))

    width = int(v_stream.get("width", 0)) if v_stream else 0
    height = int(v_stream.get("height", 0)) if v_stream else 0
    v_codec = v_stream.get("codec_name", "") if v_stream else ""
    a_codec = a_stream.get("codec_name", "") if a_stream else ""
    r_fps = v_stream.get("r_frame_rate", "0/1") if v_stream else "0/1"
    pix_fmt = v_stream.get("pix_fmt", "") if v_stream else ""

    valid = (
        width == 1080
        and height == 1920
        and v_codec == "h264"
        and a_codec == "aac"
        and duration >= 15.0
        and size_bytes > 50_000
    )

    return {
        "file": str(mp4_path),
        "valid": valid,
        "width": width,
        "height": height,
        "fps": r_fps,
        "pix_fmt": pix_fmt,
        "video_codec": v_codec,
        "audio_codec": a_codec,
        "duration_sec": round(duration_sec := duration, 2),
        "size_mb": round(size_bytes / (1024 * 1024), 2),
    }


def extract_preview_frames(
    mp4_path: Path,
    scene_timings: list[dict[str, Any]],
    out_dir: Path,
    episode_id: str,
) -> list[Path]:
    """Extract 3 crisp PNG preview frames (hook AI hero, comparison chart, CTA smart home) from MP4."""
    out_dir.mkdir(parents=True, exist_ok=True)
    last_idx = max(0, len(scene_timings) - 1)
    mid_idx = min(2, last_idx)
    pick_indices: list[int] = []
    for idx in (0, mid_idx, last_idx):
        if idx not in pick_indices:
            pick_indices.append(idx)

    extracted: list[Path] = []
    for slot, s_idx in enumerate(pick_indices, start=1):
        st = scene_timings[s_idx]
        ts = st["start"] + min(st["duration"] * 0.55, max(1.2, st["duration"] - 0.5))
        out_png = out_dir / f"{episode_id}_preview_{slot}_{st['id']}.png"
        cmd = [
            "ffmpeg", "-y",
            "-ss", f"{ts:.3f}",
            "-i", str(mp4_path),
            "-frames:v", "1",
            "-q:v", "2",
            str(out_png),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        extracted.append(out_png)
    return extracted


def build_episode(
    episode: dict[str, Any],
    config: dict[str, Any],
    renderer: WattRatioRenderer,
    output_root: Path,
    ledger: PublishLedger,
    force: bool = False,
    extract_previews: bool = False,
) -> dict[str, Any]:
    ep_id = episode["id"]
    ep_dir = output_root / ep_id
    ep_dir.mkdir(parents=True, exist_ok=True)
    final_mp4 = ep_dir / "final.mp4"
    thumb_png = ep_dir / "thumbnail.png"
    thumb_jpg = ep_dir / "thumbnail.jpg"
    audio_m4a = ep_dir / "audio_mix.m4a"
    words_json = ep_dir / "words.json"

    t0 = time.perf_counter()
    print(f"\n[WattRatio Studio] === Building episode: {ep_id} ({episode['lang'].upper()}) ===")

    if final_mp4.exists() and final_mp4.stat().st_size > 50_000 and words_json.exists() and not force:
        print(f"  -> Cached build found at {final_mp4}. Use --force to re-render.", flush=True)
        if not thumb_jpg.exists():
            renderer.render_thumbnail(episode, thumb_png, thumb_jpg)
        tts_info = json.loads(words_json.read_text(encoding="utf-8"))
        probe = verify_mp4_ffprobe(final_mp4)
        meta = export_metadata(
            episode, ep_dir, config, probe["duration_sec"], final_mp4, thumb_jpg
        )
        previews: list[str] = []
        if extract_previews:
            prev_paths = extract_preview_frames(
                final_mp4, tts_info["scene_timings"], output_root / "previews", ep_id
            )
            previews = [str(p) for p in prev_paths]
        return {"episode_id": ep_id, "probe": probe, "metadata": meta, "previews": previews}

    # 1. TTS + Word Timestamps + ASS/SRT Captions
    print("  [1/5] Generating neural voiceover (edge-tts) & karaoke captions...")
    tts_info = generate_tts_and_captions(episode, ep_dir, config)
    total_dur = float(tts_info["total_duration"])
    print(
        f"        Voice duration: {total_dur:.2f}s | Words: {tts_info['word_count']} | "
        f"Caption chunks: {tts_info['chunk_count']}"
    )

    # 2. Royalty-free Ambient Bed + Scene Whooshes + Broadcast Mix
    print("  [2/5] Mixing broadcast voice + ducked ambient synth bed + whoosh SFX...")
    mix_episode_audio(
        voice_mp3=Path(tts_info["voice_mp3"]),
        scene_timings=tts_info["scene_timings"],
        total_duration=total_dur,
        out_audio_m4a=audio_m4a,
        config=config,
    )

    # 3. Cover Thumbnails (1080x1920 -> thumbnail.jpg < 1.5MB + thumbnail.png)
    print("  [3/5] Rendering 1080x1920 cover thumbnails (thumbnail.jpg < 1.5MB & thumbnail.png)...")
    renderer.render_thumbnail(episode, thumb_png, thumb_jpg)

    # 4. Animated Motion-Graphics Video + Custom AI Hero Art + ASS Burn-in + Audio Mux
    print("  [4/5] Rendering 1080x1920 @ 30fps animated editorial scenes + burning ASS captions...")
    renderer.render_episode_video(
        episode=episode,
        scene_timings=tts_info["scene_timings"],
        total_duration=total_dur,
        audio_m4a=audio_m4a,
        ass_path=Path(tts_info["ass_path"]),
        out_mp4=final_mp4,
    )

    # 5. Verify with ffprobe + Export Metadata + Update Ledger
    print("  [5/5] Verifying MP4 via ffprobe & exporting metadata/post copy...")
    probe = verify_mp4_ffprobe(final_mp4)
    if not probe["valid"]:
        raise RuntimeError(f"Output MP4 failed ffprobe validation: {probe}")

    meta = export_metadata(
        episode=episode,
        episode_dir=ep_dir,
        config=config,
        duration_sec=probe["duration_sec"],
        video_path=final_mp4,
        thumbnail_path=thumb_jpg,
    )
    ledger.record_generated(
        episode_id=ep_id,
        lang=episode["lang"],
        video_path=final_mp4,
        thumbnail_path=thumb_jpg,
        duration_sec=probe["duration_sec"],
    )

    previews = []
    if extract_previews:
        prev_paths = extract_preview_frames(
            final_mp4, tts_info["scene_timings"], output_root / "previews", ep_id
        )
        previews = [str(p) for p in prev_paths]

    elapsed = time.perf_counter() - t0
    thumb_kb = round(thumb_jpg.stat().st_size / 1024, 1)
    print(
        f"  [OK] {ep_id} -> {probe['width']}x{probe['height']} {probe['video_codec']}/{probe['audio_codec']} "
        f"| {probe['duration_sec']}s | {probe['size_mb']} MB | thumb.jpg: {thumb_kb} KB | Built in {elapsed:.1f}s"
    )
    return {"episode_id": ep_id, "probe": probe, "metadata": meta, "previews": previews}


def run_publish_videos(
    results: list[dict[str, Any]],
    config: dict[str, Any],
    ledger: PublishLedger,
    provider: str,
    dry_run: bool,
    difusion_pub: DifusionAPIPublisher | None = None,
) -> list[dict[str, Any]]:
    pub_outputs: list[dict[str, Any]] = []
    shared_difusion = difusion_pub or DifusionAPIPublisher(config)
    yt_pub = YouTubeDataAPIPublisher()
    meta_pub = MetaGraphAPIPublisher()

    for res in results:
        meta = res["metadata"]
        if provider == "difusion_api":
            out = shared_difusion.publish(meta, ledger, dry_run=dry_run)
        elif provider == "youtube":
            out = yt_pub.publish(meta, ledger, dry_run=dry_run)
        elif provider == "meta":
            out = meta_pub.publish(meta, ledger, dry_run=dry_run)
        else:
            raise ValueError(f"Unknown publisher provider: {provider}")

        pub_outputs.append(out)
        targets = out.get("targets", [])
        if targets:
            for t in targets:
                sim_tag = f" (simulado={t.get('simulado')})" if "simulado" in t else ""
                print(
                    f"  [Video:{provider}] {meta['episode_id']} -> {t['status']}{sim_tag} "
                    f"| destino={t.get('destino')} | publicarEn={t.get('publicarEn', '-')}"
                )
        else:
            print(f"  [Video:{provider}] {meta['episode_id']} -> {out['status']}")
    return pub_outputs


def run_publish_carousels(
    carousel_metas: list[dict[str, Any]],
    ledger: PublishLedger,
    difusion_pub: DifusionAPIPublisher,
    dry_run: bool,
) -> list[dict[str, Any]]:
    outputs: list[dict[str, Any]] = []
    for c_meta in carousel_metas:
        out = difusion_pub.publish_carousel(c_meta, ledger, dry_run=dry_run)
        outputs.append(out)
        print(
            f"  [Carousel:difusion_api] {c_meta['episode_id']} -> {out['status']} "
            f"| destino={out.get('destino', '-')} | publicarEn={out.get('publicarEn', '-')}"
        )
    return outputs


def main() -> int:
    parser = argparse.ArgumentParser(description="WattRatio Video Studio Pipeline")
    parser.add_argument("--episodes", nargs="+", help="Specific episode IDs to build")
    parser.add_argument("--all", action="store_true", help="Build all episodes in episodes.json")
    parser.add_argument("--lang", choices=["en", "es"], help="Filter episodes by language")
    parser.add_argument("--force", action="store_true", help="Re-render even if cached MP4 exists")
    parser.add_argument("--extract-previews", action="store_true", help="Extract preview PNG frames")
    parser.add_argument(
        "--build-carousels",
        action="store_true",
        help="Build 4-slide 1080x1350 (4:5) Facebook carousels + carousel_meta.json",
    )
    parser.add_argument("--publish", action="store_true", help="Publish built episode videos")
    parser.add_argument(
        "--publish-carousels",
        action="store_true",
        help="Publish built 4:5 Facebook carousels via ApiDifusion POST /v1/posts",
    )
    parser.add_argument(
        "--provider",
        choices=["difusion_api", "youtube", "meta"],
        default="difusion_api",
        help="Publishing adapter to use with --publish",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run live simular=true verification on /v1/publicaciones and safe local preview on /v1/posts",
    )
    args = parser.parse_args()

    load_dotenv(BASE_DIR / ".env")
    config = json.loads((BASE_DIR / "config" / "studio_config.json").read_text(encoding="utf-8"))
    ep_catalog = json.loads((BASE_DIR / "episodes" / "episodes.json").read_text(encoding="utf-8"))
    all_episodes: list[dict[str, Any]] = ep_catalog["episodes"]

    if args.episodes:
        wanted = set(args.episodes)
        selected = [e for e in all_episodes if e["id"] in wanted]
        missing = wanted - {e["id"] for e in selected}
        if missing:
            print(f"ERROR: Unknown episode IDs: {sorted(missing)}", file=sys.stderr)
            return 1
    elif args.all or args.lang:
        selected = all_episodes
    else:
        parser.print_help()
        return 0

    if args.lang:
        selected = [e for e in selected if e["lang"] == args.lang]

    output_root = BASE_DIR / "output"
    output_root.mkdir(parents=True, exist_ok=True)
    ledger = PublishLedger(output_root / "publish_ledger.json")
    renderer = WattRatioRenderer(config)

    results: list[dict[str, Any]] = []
    for ep in selected:
        res = build_episode(
            episode=ep,
            config=config,
            renderer=renderer,
            output_root=output_root,
            ledger=ledger,
            force=args.force,
            extract_previews=args.extract_previews,
        )
        results.append(res)

    carousel_metas: list[dict[str, Any]] = []
    if args.build_carousels or args.publish_carousels:
        print("\n[WattRatio Studio] === Generating 4:5 Facebook Editorial Carousels (1080x1350) ===")
        c_gen = WattRatioCarouselGenerator(config)
        for ep in selected:
            ep_dir = output_root / ep["id"]
            c_meta_path = ep_dir / "carousel" / "carousel_meta.json"
            if args.build_carousels or args.force or not c_meta_path.exists():
                c_meta = c_gen.build_episode_carousel(ep, ep_dir)
                print(
                    f"  [Carousel] {ep['id']} -> 4x 1080x1350 slides built in {ep_dir / 'carousel'}"
                )
            else:
                c_meta = json.loads(c_meta_path.read_text(encoding="utf-8"))
                print(f"  [Carousel] {ep['id']} -> Using cached carousel at {c_meta_path}")
            carousel_metas.append(c_meta)

    # Single shared DifusionAPIPublisher instance preserves slot spacing across videos + carousels
    difusion_pub = DifusionAPIPublisher(config)
    publish_summary: dict[str, Any] = {"dry_run": args.dry_run, "videos": [], "carousels": []}

    if args.publish:
        print(f"\n[WattRatio Studio] Publishing videos via {args.provider} (dry_run={args.dry_run})...")
        publish_summary["videos"] = run_publish_videos(
            results, config, ledger, args.provider, args.dry_run, difusion_pub=difusion_pub
        )

    if args.publish_carousels:
        print(f"\n[WattRatio Studio] Publishing carousels via difusion_api (dry_run={args.dry_run})...")
        publish_summary["carousels"] = run_publish_carousels(
            carousel_metas, ledger, difusion_pub=difusion_pub, dry_run=args.dry_run
        )

    if args.publish or args.publish_carousels:
        pub_report_path = output_root / "last_publish_report.json"
        pub_report_path.write_text(
            json.dumps(publish_summary, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    # Save build summary report
    report_path = output_root / "last_build_report.json"
    report_path.write_text(
        json.dumps([r["probe"] for r in results], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\n[WattRatio Studio] Done! Built {len(results)} episode(s). Report: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
