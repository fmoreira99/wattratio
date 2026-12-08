"""Royalty-free audio bed synthesis, transition whooshes, and broadcast-level voice mixing.

Generates 100% locally synthesized ambient tech/energy pulse music + subtle transition
whooshes via FFmpeg audio filters—zero copyright risk on YouTube Shorts or Meta Reels.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any


def mix_episode_audio(
    voice_mp3: Path,
    scene_timings: list[dict[str, Any]],
    total_duration: float,
    out_audio_m4a: Path,
    config: dict[str, Any],
) -> Path:
    """Mix normalized neural voiceover with ducked ambient synth bed and scene whooshes."""
    audio_cfg = config["audio"]
    sr = int(audio_cfg.get("sample_rate", 48000))
    bitrate = str(audio_cfg.get("bitrate", "192k"))
    voice_lufs = float(audio_cfg.get("voice_target_lufs", -15.0))
    bed_db = float(audio_cfg.get("bed_volume_db", -22.0))
    whoosh_db = float(audio_cfg.get("whoosh_volume_db", -17.0))

    fade_out_start = max(0.5, total_duration - 1.3)

    # Warm, subtle modern science/data ambient chord pad (A minor 9 voicings + gentle breathing LFO)
    pad_expr = (
        "0.22*sin(2*PI*110.0*t)"
        "+0.18*sin(2*PI*164.81*t)"
        "+0.16*sin(2*PI*220.0*t)"
        "+0.14*sin(2*PI*261.63*t)"
        "+0.10*sin(2*PI*329.63*t)"
        "+0.08*sin(2*PI*392.0*t)"
    )
    lfo_expr = "(0.65+0.35*sin(2*PI*0.16*t))*(0.84+0.16*sin(2*PI*1.35*t))"
    full_expr = f"({pad_expr})*({lfo_expr})*0.55"

    filter_parts: list[str] = [
        # 1) Clean, broadcast-level neural voiceover
        (
            f"[0:a]aformat=sample_rates={sr}:channel_layouts=stereo,"
            f"highpass=f=75,"
            f"equalizer=f=3000:t=q:w=1.2:g=2.2,"
            f"acompressor=threshold=-18dB:ratio=2.4:attack=10:release=110,"
            f"loudnorm=I={voice_lufs:.1f}:TP=-1.5:LRA=9,"
            f"asplit=2[v_mix][v_sc]"
        ),
        # 2) Synthesized royalty-free ambient pulse bed
        (
            f"aevalsrc='{full_expr}|{full_expr}':s={sr}:d={total_duration:.3f},"
            f"lowpass=f=520,highpass=f=65,"
            f"aecho=0.8:0.75:55:0.25,"
            f"afade=t=in:st=0:d=0.8,"
            f"afade=t=out:st={fade_out_start:.3f}:d=1.2,"
            f"volume={bed_db:.1f}dB[bed_raw]"
        ),
        # 3) Sidechain duck the bed gently whenever narrator speaks
        (
            "[bed_raw][v_sc]sidechaincompress="
            "threshold=0.025:ratio=4.0:attack=25:release=260[bed_ducked]"
        ),
    ]

    mix_labels = ["[v_mix]", "[bed_ducked]"]

    # 4) Soft filtered pink-noise transition whooshes at each scene boundary
    transition_times = [
        float(st["start"]) for st in scene_timings[1:] if float(st["start"]) > 0.25
    ]
    for i, t_cut in enumerate(transition_times):
        delay_ms = max(0, int(round((t_cut - 0.10) * 1000)))
        filter_parts.append(
            f"anoisesrc=color=pink:sample_rate={sr}:duration=0.26,"
            f"aformat=channel_layouts=stereo,"
            f"bandpass=f=680:width_type=h:w=500,"
            f"afade=t=in:st=0:d=0.08,"
            f"afade=t=out:st=0.08:d=0.18,"
            f"volume={whoosh_db:.1f}dB,"
            f"adelay={delay_ms}|{delay_ms}[w{i}]"
        )
        mix_labels.append(f"[w{i}]")

    # 5) Final non-normalizing mix + safety limiter
    filter_parts.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
        f"alimiter=limit=0.92:level=disabled[aout]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", str(voice_mp3),
        "-filter_complex", ";".join(filter_parts),
        "-map", "[aout]",
        "-t", f"{total_duration:.3f}",
        "-c:a", "aac",
        "-b:a", bitrate,
        "-ar", str(sr),
        str(out_audio_m4a),
    ]

    proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg audio mix failed:\n{proc.stderr}")

    return out_audio_m4a
