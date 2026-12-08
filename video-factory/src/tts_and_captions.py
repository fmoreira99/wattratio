"""TTS voiceover generation (edge-tts) + word-level timestamp alignment & styled ASS/SRT captions.

Synthesizes each scene separately so visual transitions and whoosh SFX align
to the exact millisecond of speech, with automatic faster-whisper fallback if
WordBoundary events are ever unavailable.
"""

from __future__ import annotations

import asyncio
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import edge_tts


def ffprobe_duration(media_path: Path) -> float:
    """Return exact audio/video duration in seconds using ffprobe."""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(media_path),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


async def _synthesize_scene_edge_tts(
    text: str,
    voice: str,
    rate: str,
    pitch: str,
    out_mp3: Path,
) -> list[dict[str, Any]]:
    """Run edge-tts for a single scene and collect WordBoundary events."""
    communicate = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=rate,
        pitch=pitch,
        boundary="WordBoundary",
    )
    words: list[dict[str, Any]] = []
    audio_chunks: list[bytes] = []

    async for chunk in communicate.stream():
        ctype = chunk.get("type")
        if ctype == "audio":
            audio_chunks.append(chunk["data"])
        elif ctype == "WordBoundary":
            w_text = str(chunk.get("text", "")).strip()
            if not w_text:
                continue
            start_s = float(chunk["offset"]) / 1e7
            dur_s = max(float(chunk["duration"]) / 1e7, 0.06)
            words.append({
                "word": w_text,
                "start": round(start_s, 4),
                "end": round(start_s + dur_s, 4),
            })

    out_mp3.write_bytes(b"".join(audio_chunks))
    return words


def _fallback_faster_whisper_words(audio_path: Path, lang: str) -> list[dict[str, Any]]:
    """Extract word-level timestamps using faster-whisper on CPU if WordBoundary fails."""
    from faster_whisper import WhisperModel

    model = WhisperModel("tiny", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(
        str(audio_path),
        language=lang,
        word_timestamps=True,
        vad_filter=True,
    )
    words: list[dict[str, Any]] = []
    for seg in segments:
        if not seg.words:
            continue
        for w in seg.words:
            txt = w.word.strip()
            if not txt:
                continue
            words.append({
                "word": txt,
                "start": round(float(w.start), 4),
                "end": round(max(float(w.end), float(w.start) + 0.06), 4),
            })
    return words


def _is_emphasis_word(word: str) -> bool:
    """Highlight numbers, wattages, currencies, percentages, and key impact tokens in amber."""
    clean = word.strip(".,!?;:\"'()[]¿¡").lower()
    if any(ch.isdigit() for ch in clean):
        return True
    emphasis_tokens = {
        "kwh", "watts", "watt", "dollars", "pounds", "hours", "cheaper",
        "free", "wattratio", "dac", "ahorro", "vampiros", "recibo", "gratis",
        "minutos", "blackout", "inverter", "usb-c", "lifepo4", "minisplit",
        "cien", "ciento", "cincuenta", "treinta", "veinticuatro", "dieciocho",
    }
    return clean in emphasis_tokens


def _group_words_into_chunks(
    words: list[dict[str, Any]],
    max_words: int = 3,
    max_chars: int = 22,
) -> list[dict[str, Any]]:
    """Group word timestamps into punchy Shorts/Reels caption chunks without crossing scenes."""
    chunks: list[dict[str, Any]] = []
    current: list[dict[str, Any]] = []

    def flush() -> None:
        nonlocal current
        if not current:
            return
        chunks.append({
            "scene_index": current[0]["scene_index"],
            "start": current[0]["start"],
            "end": current[-1]["end"],
            "text": " ".join(w["word"] for w in current),
            "words": list(current),
        })
        current = []

    for w in words:
        if current:
            same_scene = w["scene_index"] == current[0]["scene_index"]
            gap = w["start"] - current[-1]["end"]
            proposed_len = sum(len(x["word"]) for x in current) + len(current) + len(w["word"])
            ends_sentence = current[-1]["word"][-1:] in ".!?;:"

            if (
                not same_scene
                or gap > 0.45
                or len(current) >= max_words
                or proposed_len > max_chars
                or ends_sentence
            ):
                flush()
        current.append(w)

    flush()
    return chunks


def _format_ass_time(seconds: float) -> str:
    """Format seconds as ASS timestamp H:MM:SS.cc."""
    total_cs = max(0, int(round(seconds * 100)))
    cs = total_cs % 100
    total_s = total_cs // 100
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _format_srt_time(seconds: float) -> str:
    """Format seconds as SRT timestamp HH:MM:SS,mmm."""
    total_ms = max(0, int(round(seconds * 1000)))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _escape_ass_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def build_ass_subtitles(
    chunks: list[dict[str, Any]],
    out_ass: Path,
    config: dict[str, Any],
) -> None:
    """Write word-by-word active-highlight ASS subtitles positioned in the vertical safe zone."""
    vid = config["video"]
    cap = config["captions"]
    w_res = int(vid["width"])
    h_res = int(vid["height"])

    font_name = cap.get("font_name", "Segoe UI")
    font_size = int(cap.get("font_size", 66))
    margin_v = int(cap.get("margin_v", 465))
    margin_l = int(cap.get("margin_l", 80))
    margin_r = int(cap.get("margin_r", 125))

    # ASS color format is &HAABBGGRR
    color_white = "&H00FCFAF8"     # #F8FAFC
    color_emerald = "&H0099D334"   # #34D399
    color_amber = "&H000B9EF5"     # #F59E0B
    color_outline = "&H001E0F09"   # #090F1E
    color_shadow = "&H99000000"

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w_res}
PlayResY: {h_res}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: WattCaption,{font_name},{font_size},{color_white},{color_emerald},{color_outline},{color_shadow},-1,0,0,0,100,100,0.5,0,1,6,3,2,{margin_l},{margin_r},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    lines: list[str] = [header]

    for idx, chunk in enumerate(chunks):
        words = chunk["words"]
        next_chunk_start = chunks[idx + 1]["start"] if idx + 1 < len(chunks) else chunk["end"] + 0.25

        for wi, active_w in enumerate(words):
            seg_start = active_w["start"]
            if wi + 1 < len(words):
                seg_end = words[wi + 1]["start"]
            else:
                # Hold final word briefly until next chunk (max +0.18s)
                seg_end = min(max(active_w["end"] + 0.14, seg_start + 0.08), next_chunk_start)

            if seg_end <= seg_start:
                seg_end = seg_start + 0.06

            rendered_tokens: list[str] = []
            for j, w_obj in enumerate(words):
                token = _escape_ass_text(w_obj["word"])
                if j == wi:
                    hl = color_amber if _is_emphasis_word(w_obj["word"]) else color_emerald
                    rendered_tokens.append(
                        f"{{\\c{hl}\\fscx108\\fscy108}}{token}{{\\c{color_white}\\fscx100\\fscy100}}"
                    )
                else:
                    rendered_tokens.append(token)

            dialogue_text = " ".join(rendered_tokens)
            lines.append(
                f"Dialogue: 0,{_format_ass_time(seg_start)},{_format_ass_time(seg_end)},"
                f"WattCaption,,0,0,0,,{dialogue_text}\n"
            )

    out_ass.write_text("".join(lines), encoding="utf-8")


def build_srt_subtitles(chunks: list[dict[str, Any]], out_srt: Path) -> None:
    """Export standard SRT subtitle file for YouTube/Facebook accessibility uploads."""
    blocks: list[str] = []
    for i, chunk in enumerate(chunks, start=1):
        start_str = _format_srt_time(chunk["start"])
        end_str = _format_srt_time(max(chunk["end"] + 0.12, chunk["start"] + 0.25))
        blocks.append(f"{i}\n{start_str} --> {end_str}\n{chunk['text']}\n")
    out_srt.write_text("\n".join(blocks), encoding="utf-8")


def _concatenate_scene_audio(
    scene_mp3s: list[Path],
    out_voice_mp3: Path,
    lead_in_sec: float,
    gap_sec: float,
    tail_pad_sec: float,
    sample_rate: int = 48000,
) -> None:
    """Concatenate per-scene MP3s with exact silence lead-in, gaps, and tail padding."""
    cmd: list[str] = ["ffmpeg", "-y"]
    for p in scene_mp3s:
        cmd.extend(["-i", str(p)])

    filter_parts: list[str] = []
    concat_inputs: list[str] = []
    n = len(scene_mp3s)

    if lead_in_sec > 0:
        filter_parts.append(
            f"anullsrc=r={sample_rate}:cl=mono,atrim=0:{lead_in_sec:.4f}[lead]"
        )
        concat_inputs.append("[lead]")

    for idx in range(n):
        filter_parts.append(
            f"[{idx}:a]aformat=sample_rates={sample_rate}:channel_layouts=mono[s{idx}]"
        )
        concat_inputs.append(f"[s{idx}]")
        if idx < n - 1 and gap_sec > 0:
            filter_parts.append(
                f"anullsrc=r={sample_rate}:cl=mono,atrim=0:{gap_sec:.4f}[g{idx}]"
            )
            concat_inputs.append(f"[g{idx}]")

    if tail_pad_sec > 0:
        filter_parts.append(
            f"anullsrc=r={sample_rate}:cl=mono,atrim=0:{tail_pad_sec:.4f}[tail]"
        )
        concat_inputs.append("[tail]")

    total_segments = len(concat_inputs)
    filter_parts.append(
        f"{''.join(concat_inputs)}concat=n={total_segments}:v=0:a=1[outa]"
    )

    cmd.extend([
        "-filter_complex", ";".join(filter_parts),
        "-map", "[outa]",
        "-c:a", "libmp3lame",
        "-b:a", "192k",
        str(out_voice_mp3),
    ])

    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


async def _generate_episode_tts_async(
    episode: dict[str, Any],
    episode_dir: Path,
    config: dict[str, Any],
) -> dict[str, Any]:
    lang = episode["lang"]
    voice_cfg = config["voices"][lang]
    primary_voice = voice_cfg["primary"]
    fallback_voice = voice_cfg["fallback"]
    rate = voice_cfg.get("rate", "+4%")
    pitch = voice_cfg.get("pitch", "+0Hz")

    lead_in_sec = 0.18
    gap_sec = float(config["video"].get("scene_gap_sec", 0.22))
    tail_pad_sec = 0.65

    tmp_dir = episode_dir / "_tts_scenes"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    scene_mp3s: list[Path] = []
    scene_timings: list[dict[str, Any]] = []
    all_words: list[dict[str, Any]] = []

    cursor = lead_in_sec

    for idx, scene in enumerate(episode["scenes"]):
        scene_mp3 = tmp_dir / f"scene_{idx:02d}_{scene['id']}.mp3"
        narration = re.sub(r"\s+", " ", scene["narration"]).strip()

        words: list[dict[str, Any]] = []
        used_voice = primary_voice
        try:
            words = await _synthesize_scene_edge_tts(
                narration, primary_voice, rate, pitch, scene_mp3
            )
        except Exception:
            used_voice = fallback_voice
            words = await _synthesize_scene_edge_tts(
                narration, fallback_voice, rate, pitch, scene_mp3
            )

        if not words:
            words = _fallback_faster_whisper_words(scene_mp3, lang)

        dur = ffprobe_duration(scene_mp3)
        scene_start = 0.0 if idx == 0 else cursor - (gap_sec * 0.5)
        speech_start = cursor
        speech_end = cursor + dur

        for w in words:
            all_words.append({
                "word": w["word"],
                "start": round(speech_start + w["start"], 4),
                "end": round(speech_start + w["end"], 4),
                "scene_index": idx,
            })

        scene_mp3s.append(scene_mp3)
        scene_timings.append({
            "index": idx,
            "id": scene["id"],
            "type": scene["type"],
            "voice": used_voice,
            "start": round(scene_start, 4),
            "speech_start": round(speech_start, 4),
            "speech_end": round(speech_end, 4),
            "end": round(speech_end + (gap_sec * 0.5 if idx < len(episode["scenes"]) - 1 else tail_pad_sec), 4),
        })

        cursor = speech_end + (gap_sec if idx < len(episode["scenes"]) - 1 else tail_pad_sec)

    voice_mp3 = episode_dir / "voice.mp3"
    _concatenate_scene_audio(
        scene_mp3s=scene_mp3s,
        out_voice_mp3=voice_mp3,
        lead_in_sec=lead_in_sec,
        gap_sec=gap_sec,
        tail_pad_sec=tail_pad_sec,
        sample_rate=int(config["audio"].get("sample_rate", 48000)),
    )

    total_duration = ffprobe_duration(voice_mp3)
    # Snap final scene end to exact audio file duration
    if scene_timings:
        scene_timings[-1]["end"] = round(total_duration, 4)
    for st in scene_timings:
        st["duration"] = round(st["end"] - st["start"], 4)

    cap_cfg = config["captions"]
    chunks = _group_words_into_chunks(
        all_words,
        max_words=int(cap_cfg.get("max_words_per_chunk", 3)),
        max_chars=int(cap_cfg.get("max_chars_per_chunk", 22)),
    )

    ass_path = episode_dir / "captions.ass"
    srt_path = episode_dir / "captions.srt"
    words_json_path = episode_dir / "words.json"

    build_ass_subtitles(chunks, ass_path, config)
    build_srt_subtitles(chunks, srt_path)

    payload = {
        "episode_id": episode["id"],
        "lang": lang,
        "voice_mp3": str(voice_mp3),
        "ass_path": str(ass_path),
        "srt_path": str(srt_path),
        "total_duration": round(total_duration, 4),
        "scene_timings": scene_timings,
        "word_count": len(all_words),
        "chunk_count": len(chunks),
        "words": all_words,
        "chunks": chunks,
    }
    words_json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


def generate_tts_and_captions(
    episode: dict[str, Any],
    episode_dir: Path,
    config: dict[str, Any],
) -> dict[str, Any]:
    """Synchronous entry point to generate voiceover, word timestamps, and ASS/SRT captions."""
    episode_dir.mkdir(parents=True, exist_ok=True)
    return asyncio.run(_generate_episode_tts_async(episode, episode_dir, config))
