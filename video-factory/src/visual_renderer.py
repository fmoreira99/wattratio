"""Data-driven 1080x1920 motion-graphics renderer for WattRatio Video Studio.

Renders smooth 30fps animated frames in Pillow (counting metrics, growing comparison
bars, staggered breakdown cards, live WattRatio calculator UI, drifting background
energy grid, and crossfade scene transitions) piped directly into FFmpeg with
hardcoded styled ASS captions and mixed AAC audio.
"""

from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont


# ---------------------------------------------------------------------------
# Color & Easing Utilities
# ---------------------------------------------------------------------------

def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def ease_out_cubic(t: float) -> float:
    t = clamp(t)
    return 1.0 - (1.0 - t) ** 3


def ease_out_back(t: float) -> float:
    t = clamp(t)
    c1 = 1.45
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def blend_rgb(
    c1: tuple[int, int, int],
    c2: tuple[int, int, int],
    t: float,
) -> tuple[int, int, int]:
    t = clamp(t)
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


# ---------------------------------------------------------------------------
# Font Management (Windows-safe)
# ---------------------------------------------------------------------------

class FontPack:
    def __init__(self) -> None:
        win_fonts = Path(r"C:\Windows\Fonts")
        self.bold_path = self._pick_font(
            [win_fonts / "segoeuib.ttf", win_fonts / "arialbd.ttf", win_fonts / "calibrib.ttf"]
        )
        self.reg_path = self._pick_font(
            [win_fonts / "segoeui.ttf", win_fonts / "arial.ttf", win_fonts / "calibri.ttf"]
        )
        self.mono_path = self._pick_font(
            [win_fonts / "consolab.ttf", win_fonts / "segoeuib.ttf", win_fonts / "arialbd.ttf"]
        )
        self._cache: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}

    @staticmethod
    def _pick_font(candidates: list[Path]) -> str:
        for p in candidates:
            if p.exists():
                return str(p)
        raise FileNotFoundError(f"No suitable TrueType font found among: {candidates}")

    def get(self, style: str, size: int) -> ImageFont.FreeTypeFont:
        key = (style, size)
        if key not in self._cache:
            path = {
                "bold": self.bold_path,
                "reg": self.reg_path,
                "mono": self.mono_path,
            }[style]
            self._cache[key] = ImageFont.truetype(path, size)
        return self._cache[key]


# ---------------------------------------------------------------------------
# Typography & Vector Drawing Helpers
# ---------------------------------------------------------------------------

def wrap_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
) -> list[str]:
    """Wrap text cleanly within max_width pixels, honoring explicit newlines."""
    lines: list[str] = []
    for paragraph in text.split("\n"):
        words = paragraph.split()
        if not words:
            lines.append("")
            continue
        cur = words[0]
        for w in words[1:]:
            candidate = f"{cur} {w}"
            bbox = draw.textbbox((0, 0), candidate, font=font)
            if (bbox[2] - bbox[0]) <= max_width:
                cur = candidate
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def fit_single_line_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    fonts: FontPack,
    style: str,
    max_size: int,
    min_size: int,
    max_width: int,
) -> ImageFont.FreeTypeFont:
    """Shrink font size dynamically if needed so a single line never overflows max_width."""
    size = max_size
    while size > min_size:
        f = fonts.get(style, size)
        bbox = draw.textbbox((0, 0), text, font=f)
        if (bbox[2] - bbox[0]) <= max_width:
            return f
        size -= 3
    return fonts.get(style, min_size)


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    cx: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
) -> tuple[int, int, int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = int(cx - tw / 2)
    draw.text((x, y), text, font=font, fill=fill)
    return (x, y, x + tw, y + th)


def draw_lightning_bolt(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    scale: float,
    fill: tuple[int, int, int],
) -> None:
    """Draw a crisp vector lightning bolt icon centered at (cx, cy)."""
    pts = [
        (cx + 2 * scale, cy - 16 * scale),
        (cx - 11 * scale, cy + 2 * scale),
        (cx - 1 * scale, cy + 2 * scale),
        (cx - 4 * scale, cy + 16 * scale),
        (cx + 11 * scale, cy - 3 * scale),
        (cx + 1 * scale, cy - 3 * scale),
    ]
    draw.polygon(pts, fill=fill)


def draw_pill(
    draw: ImageDraw.ImageDraw,
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    fill: tuple[int, int, int],
    outline: tuple[int, int, int] | None = None,
    width: int = 2,
) -> None:
    radius = max(4, (y2 - y1) // 2)
    draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=fill, outline=outline, width=width)


def draw_card(
    draw: ImageDraw.ImageDraw,
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    fill: tuple[int, int, int],
    outline: tuple[int, int, int],
    radius: int = 28,
    width: int = 2,
    top_stripe: tuple[int, int, int] | None = None,
) -> None:
    draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=fill, outline=outline, width=width)
    if top_stripe is not None:
        draw.rounded_rectangle(
            [x1 + 28, y1, x2 - 28, y1 + 6],
            radius=3,
            fill=top_stripe,
        )


# ---------------------------------------------------------------------------
# Studio Renderer Class
# ---------------------------------------------------------------------------

class WattRatioRenderer:
    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.W = int(config["video"]["width"])
        self.H = int(config["video"]["height"])
        self.fps = int(config["video"]["fps"])
        self.fonts = FontPack()

        pal = config["palette"]
        self.c_bg_deep = hex_to_rgb(pal["bg_deep"])
        self.c_bg_dark = hex_to_rgb(pal["bg_dark"])
        self.c_card = hex_to_rgb(pal["card_surface"])
        self.c_card_alt = hex_to_rgb(pal.get("card_surface_alt", "#162033"))
        self.c_border = hex_to_rgb(pal["card_border"])
        self.c_emerald = hex_to_rgb(pal["emerald"])
        self.c_emerald_hi = hex_to_rgb(pal.get("emerald_bright", "#34D399"))
        self.c_amber = hex_to_rgb(pal["amber"])
        self.c_red = hex_to_rgb(pal["red"])
        self.c_white = hex_to_rgb(pal["white"])
        self.c_muted = hex_to_rgb(pal["muted"])
        self.c_grid = (24, 37, 62)

        self.accents = {
            "emerald": self.c_emerald,
            "amber": self.c_amber,
            "red": self.c_red,
        }
        self._bg_cache: dict[str, Image.Image] = {}

    def _accent_color(self, name: str) -> tuple[int, int, int]:
        return self.accents.get(name, self.c_emerald)

    def _get_base_bg(self, accent_name: str) -> Image.Image:
        """Pre-render smooth vertical gradient + subtle radial glow orb per accent."""
        if accent_name in self._bg_cache:
            return self._bg_cache[accent_name]

        accent = self._accent_color(accent_name)
        # Render at 1/4 resolution for fast smooth gradients, then upscale with BICUBIC
        sw, sh = self.W // 4, self.H // 4
        img = Image.new("RGB", (sw, sh))
        px = img.load()

        orb1_x, orb1_y, orb1_r = sw * 0.50, sh * 0.28, sw * 0.68
        orb2_x, orb2_y, orb2_r = sw * 0.18, sh * 0.72, sw * 0.55

        for y in range(sh):
            ny = y / sh
            # Rich dark slate vertical gradient
            if ny < 0.55:
                base = blend_rgb(self.c_bg_deep, self.c_bg_dark, ny / 0.55)
            else:
                base = blend_rgb(self.c_bg_dark, (7, 11, 22), (ny - 0.55) / 0.45)

            for x in range(sw):
                d1 = math.hypot(x - orb1_x, y - orb1_y) / orb1_r
                g1 = max(0.0, 1.0 - d1) ** 2.4 * 0.24

                d2 = math.hypot(x - orb2_x, y - orb2_y) / orb2_r
                g2 = max(0.0, 1.0 - d2) ** 2.4 * 0.10

                r = min(255, int(base[0] + accent[0] * g1 + self.c_emerald[0] * g2))
                g = min(255, int(base[1] + accent[1] * g1 + self.c_emerald[1] * g2))
                b = min(255, int(base[2] + accent[2] * g1 + self.c_emerald[2] * g2))
                px[x, y] = (r, g, b)

        full = img.resize((self.W, self.H), Image.Resampling.BICUBIC)
        self._bg_cache[accent_name] = full
        return full

    def _draw_animated_bg_grid(
        self,
        draw: ImageDraw.ImageDraw,
        t_global: float,
        accent: tuple[int, int, int],
    ) -> None:
        """Draw subtle drifting energy grid lines and bottom caption-zone backdrop."""
        spacing = 90
        offset_y = int((t_global * 22.0) % spacing)
        line_col = (22, 34, 56)

        for x in range(spacing, self.W, spacing):
            draw.line([(x, 0), (x, self.H)], fill=line_col, width=1)
        for y in range(-offset_y, self.H, spacing):
            if 0 <= y <= self.H:
                draw.line([(0, y), (self.W, y)], fill=line_col, width=1)

        # Subtle pulsing intersection nodes in upper graphic area
        pulse = 0.35 + 0.25 * math.sin(t_global * 2.6)
        dot_col = blend_rgb(self.c_bg_dark, accent, pulse * 0.45)
        for gx in range(spacing, self.W, spacing * 2):
            for gy in range(spacing - offset_y, 1220, spacing * 2):
                if 160 < gy < 1200:
                    draw.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=dot_col)

        # Clean subtle dark card band tightly framing the caption safe zone (y=1315..1465)
        draw.rounded_rectangle(
            [72, 1315, 976, 1465],
            radius=28,
            fill=(10, 16, 30),
            outline=(28, 44, 70),
            width=2,
        )

    def _draw_chrome(
        self,
        draw: ImageDraw.ImageDraw,
        episode: dict[str, Any],
        t_global: float,
        total_duration: float,
        scene_timings: list[dict[str, Any]],
    ) -> None:
        """Draw top progress bar + WattRatio brand pill + category tag."""
        # 1) Top progress bar (y=52)
        bar_x1, bar_x2, bar_y, bar_h = 64, self.W - 64, 52, 8
        draw.rounded_rectangle([bar_x1, bar_y, bar_x2, bar_y + bar_h], radius=4, fill=(30, 41, 59))
        pct = clamp(t_global / max(total_duration, 0.01))
        fill_w = max(12, int((bar_x2 - bar_x1) * pct))
        draw.rounded_rectangle(
            [bar_x1, bar_y, bar_x1 + fill_w, bar_y + bar_h],
            radius=4,
            fill=self.c_emerald,
        )
        # Bright leading glow dot
        tip_x = bar_x1 + fill_w
        draw.ellipse([tip_x - 6, bar_y - 2, tip_x + 6, bar_y + bar_h + 2], fill=self.c_emerald_hi)

        # Scene segment ticks
        for st in scene_timings[1:]:
            tx = bar_x1 + int((bar_x2 - bar_x1) * clamp(st["start"] / max(total_duration, 0.01)))
            draw.rectangle([tx - 1, bar_y, tx + 1, bar_y + bar_h], fill=self.c_bg_deep)

        # 2) Brand Pill (left, y=90..152)
        draw_pill(draw, 64, 90, 355, 152, fill=(19, 32, 54), outline=self.c_emerald, width=2)
        draw_lightning_bolt(draw, 102, 121, scale=1.15, fill=self.c_emerald_hi)
        f_brand = self.fonts.get("bold", 30)
        draw.text((126, 101), "WATT", font=f_brand, fill=self.c_white)
        w_watt = draw.textbbox((0, 0), "WATT", font=f_brand)[2]
        draw.text((126 + w_watt, 101), "RATIO", font=f_brand, fill=self.c_emerald_hi)

        # 3) Category Tag Pill (right, y=94..148)
        cat = episode.get("category", "ENERGY MATH").upper()
        f_cat = self.fonts.get("bold", 24)
        cat_w = draw.textbbox((0, 0), cat, font=f_cat)[2]
        pill_x1 = self.W - 64 - cat_w - 44
        draw_pill(draw, pill_x1, 94, self.W - 64, 148, fill=(22, 33, 52), outline=self.c_border, width=2)
        draw.text((pill_x1 + 22, 105), cat, font=f_cat, fill=self.c_muted)

        # 4) Subtle domain micro-footer inside bottom safe boundary (above bottom 22% UI)
        lang = episode.get("lang", "en")
        domain_hint = self.config["brand"]["cta_display"].get(lang, "wattratio.com")
        f_tiny = self.fonts.get("mono", 22)
        draw.text((92, 1480), domain_hint, font=f_tiny, fill=(75, 95, 125))
        draw_lightning_bolt(draw, 80, 1492, scale=0.55, fill=self.c_emerald)

    def _draw_scene_header(
        self,
        draw: ImageDraw.ImageDraw,
        eyebrow: str,
        headline: str,
        accent: tuple[int, int, int],
        enter_p: float,
    ) -> int:
        """Draw animated eyebrow pill + bold wrapped headline; returns bottom Y."""
        y_shift = int((1.0 - enter_p) * 32)
        eyebrow_y = 192 + y_shift

        f_eye = self.fonts.get("bold", 26)
        ew = draw.textbbox((0, 0), eyebrow.upper(), font=f_eye)[2]
        px1 = (self.W - (ew + 52)) // 2
        px2 = px1 + ew + 52
        pill_bg = blend_rgb(self.c_bg_dark, accent, 0.22)
        draw_pill(draw, px1, eyebrow_y, px2, eyebrow_y + 52, fill=pill_bg, outline=accent, width=2)
        draw_centered_text(draw, self.W // 2, eyebrow_y + 9, eyebrow.upper(), f_eye, accent)

        # Headline
        f_head = self.fonts.get("bold", 64)
        lines = wrap_text(draw, headline, f_head, max_width=920)
        if len(lines) > 2:
            f_head = self.fonts.get("bold", 54)
            lines = wrap_text(draw, headline, f_head, max_width=920)

        hy = eyebrow_y + 72
        for line in lines[:3]:
            draw_centered_text(draw, self.W // 2, hy, line, f_head, self.c_white)
            hy += int(f_head.size * 1.18)
        return hy

    # -----------------------------------------------------------------------
    # Scene Type 1: Hook Alert
    # -----------------------------------------------------------------------
    def _render_hook_alert(
        self,
        draw: ImageDraw.ImageDraw,
        scene: dict[str, Any],
        t_local: float,
        t_global: float,
    ) -> None:
        accent = self._accent_color(scene.get("accent", "red"))
        enter = ease_out_cubic(t_local / 0.55)
        y_after_head = self._draw_scene_header(
            draw, scene["eyebrow"], scene["headline"], accent, enter
        )

        # Hero Metric Card
        card_y1 = max(y_after_head + 28, 455)
        card_y2 = 975
        slide_y = int((1.0 - ease_out_cubic(t_local / 0.65)) * 45)
        cy1, cy2 = card_y1 + slide_y, card_y2 + slide_y

        pulse = 0.5 + 0.5 * math.sin(t_global * 4.5)
        border_col = blend_rgb(self.c_border, accent, 0.55 + 0.35 * pulse)
        draw_card(draw, 72, cy1, self.W - 72, cy2, self.c_card, border_col, radius=34, width=3, top_stripe=accent)

        # Animated count-up Hero Number
        num_p = ease_out_cubic((t_local - 0.12) / 0.95)
        target_num = float(scene.get("hero_number", 100))
        cur_val = int(round(target_num * num_p))
        prefix = scene.get("hero_prefix", "")
        suffix = scene.get("hero_suffix", "")
        val_str = f"{prefix}{cur_val:,}{suffix}"

        f_hero = fit_single_line_font(draw, val_str, self.fonts, "bold", 168, 96, 840)
        draw_centered_text(draw, self.W // 2, cy1 + 78, val_str, f_hero, accent)

        # Sublabel pill inside card
        sublabel = scene.get("hero_sublabel", "")
        f_sub = self.fonts.get("bold", 32)
        sw = draw.textbbox((0, 0), sublabel, font=f_sub)[2]
        spx1 = (self.W - (sw + 56)) // 2
        draw_pill(
            draw,
            spx1,
            cy1 + 290,
            spx1 + sw + 56,
            cy1 + 354,
            fill=blend_rgb(self.c_card_alt, accent, 0.24),
            outline=accent,
            width=2,
        )
        draw_centered_text(draw, self.W // 2, cy1 + 302, sublabel, f_sub, self.c_white)

        # Animated live energy telemetry bars at bottom of Hero Card
        bar_area_y = cy2 - 102
        num_bars = 24
        bw = 22
        gap = 12
        total_w = num_bars * bw + (num_bars - 1) * gap
        start_x = (self.W - total_w) // 2
        for i in range(num_bars):
            wave = 0.32 + 0.68 * abs(math.sin(t_global * 3.8 + i * 0.42))
            bh = int(14 + 46 * wave * enter)
            bx = start_x + i * (bw + gap)
            bar_col = blend_rgb(self.c_card_alt, accent, 0.35 + 0.65 * (i / num_bars))
            draw.rounded_rectangle(
                [bx, bar_area_y + (60 - bh), bx + bw, bar_area_y + 60],
                radius=5,
                fill=bar_col,
            )

        # Subtext below card
        subtext = scene.get("subtext", "")
        if subtext:
            f_note = self.fonts.get("reg", 36)
            lines = wrap_text(draw, subtext, f_note, max_width=880)
            ny = 1025 + int((1.0 - enter) * 20)
            for line in lines[:2]:
                draw_centered_text(draw, self.W // 2, ny, line, f_note, self.c_muted)
                ny += 48

    # -----------------------------------------------------------------------
    # Scene Type 2: Formula Breakdown
    # -----------------------------------------------------------------------
    def _render_formula_breakdown(
        self,
        draw: ImageDraw.ImageDraw,
        scene: dict[str, Any],
        t_local: float,
        t_global: float,
    ) -> None:
        accent = self._accent_color(scene.get("accent", "amber"))
        enter = ease_out_cubic(t_local / 0.50)
        y_head = self._draw_scene_header(draw, scene["eyebrow"], scene["headline"], accent, enter)

        # Equation Pills Row
        pills = scene.get("formula_pills", [])
        pill_y = max(y_head + 22, 410)
        f_pill = self.fonts.get("mono", 30)
        gap = 12
        widths: list[int] = []
        for p in pills:
            w = draw.textbbox((0, 0), p, font=f_pill)[2]
            widths.append(w + (28 if len(p) <= 2 else 36))
        total_w = sum(widths) + gap * max(0, len(widths) - 1)
        if total_w > 940:
            f_pill = self.fonts.get("mono", 25)
            widths = [draw.textbbox((0, 0), p, font=f_pill)[2] + 24 for p in pills]
            total_w = sum(widths) + gap * max(0, len(widths) - 1)

        px = (self.W - total_w) // 2
        for i, (text, pw) in enumerate(zip(pills, widths)):
            p_anim = ease_out_cubic((t_local - i * 0.08) / 0.35)
            dy = int((1.0 - p_anim) * 18)
            is_op = text in {"×", "+", "−", "=", "/"}
            bg = self.c_bg_dark if is_op else self.c_card
            out = accent if not is_op else self.c_bg_dark
            if not is_op:
                draw.rounded_rectangle(
                    [px, pill_y + dy, px + pw, pill_y + 68 + dy],
                    radius=16,
                    fill=bg,
                    outline=out,
                    width=2,
                )
            draw_centered_text(
                draw,
                px + pw // 2,
                pill_y + 16 + dy,
                text,
                f_pill,
                accent if is_op else self.c_white,
            )
            px += pw + gap

        # Highlighted Result Box
        res_p = ease_out_cubic((t_local - 0.30) / 0.50)
        ry1 = pill_y + 92 + int((1.0 - res_p) * 24)
        ry2 = ry1 + 148
        draw_card(
            draw,
            72,
            ry1,
            self.W - 72,
            ry2,
            fill=blend_rgb(self.c_card, accent, 0.16),
            outline=accent,
            radius=26,
            width=3,
        )
        f_rlbl = self.fonts.get("bold", 25)
        draw_centered_text(
            draw, self.W // 2, ry1 + 18, scene.get("result_label", "").upper(), f_rlbl, accent
        )
        res_val = scene.get("result_value", "")
        f_rval = fit_single_line_font(draw, res_val, self.fonts, "bold", 68, 42, 860)
        draw_centered_text(draw, self.W // 2, ry1 + 56, res_val, f_rval, self.c_white)

        # Breakdown Rows Card
        rows = scene.get("rows", [])
        list_y = ry2 + 30
        row_h = 122
        row_gap = 18
        for i, row in enumerate(rows[:3]):
            rp = ease_out_cubic((t_local - 0.55 - i * 0.25) / 0.45)
            dx = int((1.0 - rp) * 70)
            y1 = list_y + i * (row_h + row_gap)
            y2 = y1 + row_h
            rc = self._accent_color(row.get("color", "emerald"))
            draw_card(draw, 72 + dx, y1, self.W - 72 + dx, y2, self.c_card, self.c_border, radius=22, width=2)
            # Left color bar
            draw.rounded_rectangle([72 + dx, y1 + 18, 84 + dx, y2 - 18], radius=4, fill=rc)

            f_lbl = fit_single_line_font(draw, row["label"], self.fonts, "reg", 31, 23, 520)
            draw.text((108 + dx, y1 + 40), row["label"], font=f_lbl, fill=self.c_white)

            f_val = fit_single_line_font(draw, row["value"], self.fonts, "bold", 34, 24, 340)
            vw = draw.textbbox((0, 0), row["value"], font=f_val)[2]
            draw.text((self.W - 102 - vw + dx, y1 + 38), row["value"], font=f_val, fill=rc)

    # -----------------------------------------------------------------------
    # Scene Type 3: Comparison Bars
    # -----------------------------------------------------------------------
    def _render_comparison_bars(
        self,
        draw: ImageDraw.ImageDraw,
        scene: dict[str, Any],
        t_local: float,
        t_global: float,
    ) -> None:
        accent = self._accent_color(scene.get("accent", "emerald"))
        enter = ease_out_cubic(t_local / 0.45)
        y_head = self._draw_scene_header(draw, scene["eyebrow"], scene["headline"], accent, enter)

        # Dramatic Delta Badge Pill
        badge_text = scene.get("delta_badge", "")
        badge_y = max(y_head + 24, 408)
        bp = ease_out_back((t_local - 0.25) / 0.50)
        f_badge = self.fonts.get("bold", 40)
        bw = draw.textbbox((0, 0), badge_text, font=f_badge)[2] + 74
        bx1 = int(self.W // 2 - (bw * clamp(bp, 0.2, 1.05)) / 2)
        bx2 = int(self.W // 2 + (bw * clamp(bp, 0.2, 1.05)) / 2)
        draw_pill(draw, bx1, badge_y, bx2, badge_y + 72, fill=self.c_emerald, outline=self.c_emerald_hi, width=3)
        if bp > 0.35:
            draw_centered_text(draw, self.W // 2, badge_y + 11, badge_text, f_badge, self.c_bg_deep)

        # Chart Container Card
        bars = scene.get("bars", [])
        card_y1 = badge_y + 98
        card_y2 = 1072
        draw_card(draw, 72, card_y1, self.W - 72, card_y2, self.c_card, self.c_border, radius=30, width=2)

        # Subtle vertical gridlines inside chart area
        track_x1 = 112
        track_x2 = self.W - 112
        track_w = track_x2 - track_x1
        for frac in (0.25, 0.50, 0.75, 1.0):
            gx = track_x1 + int(track_w * frac)
            draw.line([(gx, card_y1 + 26), (gx, card_y2 - 26)], fill=(38, 52, 74), width=1)

        count = max(1, len(bars))
        slot_h = (card_y2 - card_y1 - 50) // count

        for i, bar in enumerate(bars):
            by = card_y1 + 28 + i * slot_h
            bc = self._accent_color(bar.get("color", "emerald"))
            grow = ease_out_cubic((t_local - 0.35 - i * 0.22) / 0.85)

            # Label + Value header row
            f_blbl = fit_single_line_font(draw, bar["label"], self.fonts, "bold", 34, 25, 580)
            draw.text((track_x1, by), bar["label"], font=f_blbl, fill=self.c_white)

            val_txt = bar["display_value"]
            f_bval = fit_single_line_font(draw, val_txt, self.fonts, "bold", 38, 28, 300)
            vw = draw.textbbox((0, 0), val_txt, font=f_bval)[2]
            draw.text((track_x2 - vw, by - 2), val_txt, font=f_bval, fill=bc)

            # Sublabel
            f_sub = fit_single_line_font(draw, bar.get("sublabel", ""), self.fonts, "reg", 24, 20, 820)
            draw.text((track_x1, by + 44), bar.get("sublabel", ""), font=f_sub, fill=self.c_muted)

            # Bar Track
            bar_top = by + 84
            bar_h = 56 if count <= 2 else 46
            draw.rounded_rectangle(
                [track_x1, bar_top, track_x2, bar_top + bar_h],
                radius=bar_h // 2,
                fill=self.c_bg_dark,
                outline=(42, 56, 80),
                width=2,
            )

            # Animated Bar Fill
            ratio = clamp(float(bar["value"]) / max(float(bar["max_value"]), 0.01), 0.04, 1.0)
            fill_px = max(bar_h, int(track_w * ratio * grow))
            if grow > 0.02:
                draw.rounded_rectangle(
                    [track_x1, bar_top, track_x1 + fill_px, bar_top + bar_h],
                    radius=bar_h // 2,
                    fill=bc,
                )
                # Subtle top highlight sheen on bar
                draw.rounded_rectangle(
                    [track_x1 + 10, bar_top + 6, max(track_x1 + 26, track_x1 + fill_px - 10), bar_top + 14],
                    radius=4,
                    fill=blend_rgb(bc, self.c_white, 0.35),
                )

            # Watts tag inside or right beside bar
            wtag = bar.get("watts_tag", "")
            if wtag and grow > 0.35:
                f_wt = self.fonts.get("bold", 23)
                wt_w = draw.textbbox((0, 0), wtag, font=f_wt)[2]
                if fill_px > wt_w + 36:
                    draw.text(
                        (track_x1 + fill_px - wt_w - 18, bar_top + (bar_h - 28) // 2),
                        wtag,
                        font=f_wt,
                        fill=self.c_bg_deep,
                    )
                else:
                    draw.text(
                        (track_x1 + fill_px + 14, bar_top + (bar_h - 28) // 2),
                        wtag,
                        font=f_wt,
                        fill=bc,
                    )

        # Footer takeaway note
        footer = scene.get("footer_note", "")
        if footer:
            draw.rounded_rectangle(
                [72, 1096, self.W - 72, 1188],
                radius=20,
                fill=blend_rgb(self.c_bg_dark, self.c_emerald, 0.14),
                outline=self.c_emerald,
                width=2,
            )
            f_foot = fit_single_line_font(draw, footer, self.fonts, "bold", 28, 21, 880)
            draw_centered_text(draw, self.W // 2, 1126, footer, f_foot, self.c_white)

    # -----------------------------------------------------------------------
    # Scene Type 4: Staggered List Cards (Tips / Vampires)
    # -----------------------------------------------------------------------
    def _render_list_cards(
        self,
        draw: ImageDraw.ImageDraw,
        scene: dict[str, Any],
        t_local: float,
        t_global: float,
    ) -> None:
        accent = self._accent_color(scene.get("accent", "emerald"))
        enter = ease_out_cubic(t_local / 0.45)
        y_head = self._draw_scene_header(draw, scene["eyebrow"], scene["headline"], accent, enter)

        items = scene.get("items", [])
        start_y = max(y_head + 24, 412)
        card_h = 176
        gap = 22

        for i, item in enumerate(items[:3]):
            ip = ease_out_cubic((t_local - 0.25 - i * 0.45) / 0.50)
            dx = int((1.0 - ip) * 110)
            y1 = start_y + i * (card_h + gap)
            y2 = y1 + card_h
            ic = self._accent_color(item.get("color", "emerald"))

            draw_card(
                draw,
                72 + dx,
                y1,
                self.W - 72 + dx,
                y2,
                self.c_card,
                blend_rgb(self.c_border, ic, 0.45),
                radius=26,
                width=2,
            )

            # Left Metric Badge Box
            bx1, by1, bx2, by2 = 96 + dx, y1 + 26, 238 + dx, y2 - 26
            draw.rounded_rectangle(
                [bx1, by1, bx2, by2],
                radius=20,
                fill=blend_rgb(self.c_bg_dark, ic, 0.22),
                outline=ic,
                width=2,
            )
            badge_txt = item.get("badge", f"#{i+1}")
            f_bg = fit_single_line_font(draw, badge_txt, self.fonts, "bold", 38, 24, 124)
            draw_centered_text(draw, (bx1 + bx2) // 2, by1 + (by2 - by1 - f_bg.size) // 2 - 4, badge_txt, f_bg, ic)

            # Title + Description
            f_t = fit_single_line_font(draw, item["title"], self.fonts, "bold", 36, 26, 700)
            draw.text((264 + dx, y1 + 32), item["title"], font=f_t, fill=self.c_white)

            f_d = fit_single_line_font(draw, item["desc"], self.fonts, "reg", 27, 21, 700)
            draw.text((264 + dx, y1 + 88), item["desc"], font=f_d, fill=self.c_muted)

            # Subtle animated bottom accent bar
            bar_w = int(680 * ip)
            if bar_w > 10:
                draw.rounded_rectangle(
                    [264 + dx, y2 - 24, 264 + dx + bar_w, y2 - 16],
                    radius=4,
                    fill=ic,
                )

        # Summary Banner at bottom
        sp = ease_out_cubic((t_local - 1.45) / 0.50)
        sy1 = start_y + 3 * (card_h + gap) + 14 + int((1.0 - sp) * 28)
        sy2 = min(1182, sy1 + 132)
        draw_card(
            draw,
            72,
            sy1,
            self.W - 72,
            sy2,
            fill=blend_rgb(self.c_card_alt, accent, 0.22),
            outline=accent,
            radius=26,
            width=3,
        )
        f_sl = self.fonts.get("bold", 24)
        draw_centered_text(draw, self.W // 2, sy1 + 16, scene.get("summary_label", "").upper(), f_sl, accent)
        s_val = scene.get("summary_value", "")
        f_sv = fit_single_line_font(draw, s_val, self.fonts, "bold", 48, 32, 860)
        draw_centered_text(draw, self.W // 2, sy1 + 52, s_val, f_sv, self.c_white)

    # -----------------------------------------------------------------------
    # Scene Type 5: Live WattRatio Calculator CTA
    # -----------------------------------------------------------------------
    def _render_calculator_cta(
        self,
        draw: ImageDraw.ImageDraw,
        scene: dict[str, Any],
        episode: dict[str, Any],
        t_local: float,
        t_global: float,
    ) -> None:
        accent = self.c_emerald
        enter = ease_out_cubic(t_local / 0.45)
        y_head = self._draw_scene_header(draw, scene["eyebrow"], scene["headline"], accent, enter)

        # Mockup App Window Card
        cy1 = max(y_head + 18, 396)
        cy2 = 1020
        draw_card(draw, 72, cy1, self.W - 72, cy2, self.c_card, self.c_emerald, radius=30, width=3)

        # Top Window Bar
        draw.rounded_rectangle([74, cy1 + 2, self.W - 74, cy1 + 70], radius=28, fill=(17, 26, 44))
        draw.rectangle([74, cy1 + 42, self.W - 74, cy1 + 72], fill=(17, 26, 44))
        draw.line([(74, cy1 + 72), (self.W - 74, cy1 + 72)], fill=self.c_border, width=2)

        # Window dots
        for di, dcol in enumerate([self.c_red, self.c_amber, self.c_emerald]):
            dx = 112 + di * 28
            draw.ellipse([dx - 8, cy1 + 28, dx + 8, cy1 + 44], fill=dcol)

        # URL bar inside mockup
        lang = episode.get("lang", "en")
        url_disp = self.config["brand"]["cta_display"].get(lang, "wattratio.com")
        f_url = self.fonts.get("mono", 24)
        draw_pill(draw, 220, cy1 + 16, self.W - 220, cy1 + 56, fill=self.c_bg_deep, outline=self.c_border, width=1)
        draw_centered_text(draw, self.W // 2, cy1 + 23, url_disp, f_url, self.c_emerald_hi)

        # Live blinking dot on right
        blink = 0.4 + 0.6 * abs(math.sin(t_global * 4.0))
        draw.ellipse(
            [self.W - 134, cy1 + 28, self.W - 118, cy1 + 44],
            fill=blend_rgb(self.c_bg_deep, self.c_emerald_hi, blink),
        )

        # Input rows animating sequentially
        inputs = scene.get("calc_inputs", [])
        iy = cy1 + 96
        for i, inp in enumerate(inputs[:3]):
            ip = ease_out_cubic((t_local - 0.15 - i * 0.25) / 0.40)
            active = (0.15 + i * 0.25) <= t_local <= (0.85 + i * 0.25)
            border_c = self.c_emerald_hi if active else self.c_border
            draw.rounded_rectangle(
                [108, iy, self.W - 108, iy + 96],
                radius=18,
                fill=self.c_bg_dark,
                outline=border_c,
                width=2,
            )
            f_il = self.fonts.get("bold", 22)
            draw.text((134, iy + 12), inp["label"].upper(), font=f_il, fill=self.c_muted)

            val_txt = inp["value"]
            shown_len = max(1, int(len(val_txt) * ip))
            f_iv = fit_single_line_font(draw, val_txt, self.fonts, "bold", 32, 23, 780)
            draw.text((134, iy + 44), val_txt[:shown_len], font=f_iv, fill=self.c_white)
            iy += 112

        # Glowing Calculator Result Box
        rp = ease_out_cubic((t_local - 0.85) / 0.45)
        ry1 = iy + 10
        ry2 = cy2 - 26
        glow_b = blend_rgb(self.c_emerald, self.c_emerald_hi, 0.5 + 0.5 * math.sin(t_global * 5.0))
        draw.rounded_rectangle(
            [108, ry1, self.W - 108, ry2],
            radius=22,
            fill=blend_rgb(self.c_bg_deep, self.c_emerald, 0.24 * rp),
            outline=glow_b,
            width=3,
        )
        f_rl = self.fonts.get("bold", 24)
        draw_centered_text(draw, self.W // 2, ry1 + 16, scene.get("calc_result_label", "").upper(), f_rl, self.c_emerald_hi)
        res_txt = scene.get("calc_result_value", "")
        f_rv = fit_single_line_font(draw, res_txt, self.fonts, "bold", 54, 34, 800)
        if rp > 0.15:
            draw_centered_text(draw, self.W // 2, ry1 + 52, res_txt, f_rv, self.c_white)

        # CTA Button below mockup
        btn_y1 = 1052
        btn_y2 = 1148
        pulse_scale = 1.0 + 0.018 * math.sin(t_global * 5.5)
        half_w = int(455 * pulse_scale)
        draw_pill(
            draw,
            self.W // 2 - half_w,
            btn_y1,
            self.W // 2 + half_w,
            btn_y2,
            fill=self.c_emerald,
            outline=self.c_emerald_hi,
            width=3,
        )
        cta_txt = scene.get("cta_button", "FREE CALCULATOR IN PINNED COMMENT")
        f_cta = fit_single_line_font(draw, cta_txt, self.fonts, "bold", 34, 24, 830)
        draw_centered_text(draw, self.W // 2, btn_y1 + 26, cta_txt, f_cta, self.c_bg_deep)

        hint = scene.get("cta_url_hint", "")
        if hint:
            f_hint = self.fonts.get("reg", 26)
            draw_centered_text(draw, self.W // 2, btn_y2 + 18, hint, f_hint, self.c_muted)

    # -----------------------------------------------------------------------
    # Master Frame Composer
    # -----------------------------------------------------------------------
    def render_scene_frame(
        self,
        episode: dict[str, Any],
        scene: dict[str, Any],
        t_local: float,
        t_global: float,
        total_duration: float,
        scene_timings: list[dict[str, Any]],
    ) -> Image.Image:
        accent_name = scene.get("accent", episode.get("accent", "emerald"))
        img = self._get_base_bg(accent_name).copy()
        draw = ImageDraw.Draw(img)

        self._draw_animated_bg_grid(draw, t_global, self._accent_color(accent_name))
        self._draw_chrome(draw, episode, t_global, total_duration, scene_timings)

        stype = scene["type"]
        if stype == "hook_alert":
            self._render_hook_alert(draw, scene, t_local, t_global)
        elif stype == "formula_breakdown":
            self._render_formula_breakdown(draw, scene, t_local, t_global)
        elif stype == "comparison_bars":
            self._render_comparison_bars(draw, scene, t_local, t_global)
        elif stype == "list_cards":
            self._render_list_cards(draw, scene, t_local, t_global)
        elif stype == "calculator_cta":
            self._render_calculator_cta(draw, scene, episode, t_local, t_global)
        else:
            self._render_hook_alert(draw, scene, t_local, t_global)

        return img

    # -----------------------------------------------------------------------
    # Cover Thumbnail Renderer (1080x1920)
    # -----------------------------------------------------------------------
    def render_thumbnail(self, episode: dict[str, Any], out_png: Path) -> Path:
        """Render a high-CTR 1080x1920 Shorts/Reels cover thumbnail."""
        thumb = episode.get("thumbnail", {})
        accent_name = thumb.get("accent", episode.get("accent", "emerald"))
        accent = self._accent_color(accent_name)

        img = self._get_base_bg(accent_name).copy()
        draw = ImageDraw.Draw(img)

        # Crisp tech grid background
        for x in range(90, self.W, 90):
            draw.line([(x, 0), (x, self.H)], fill=(22, 34, 56), width=1)
        for y in range(90, self.H, 90):
            draw.line([(0, y), (self.W, y)], fill=(22, 34, 56), width=1)

        # Brand badge at top center
        draw_pill(draw, 355, 165, 725, 245, fill=(18, 30, 52), outline=self.c_emerald, width=3)
        draw_lightning_bolt(draw, 405, 205, scale=1.45, fill=self.c_emerald_hi)
        f_b = self.fonts.get("bold", 40)
        draw.text((438, 178), "WATT", font=f_b, fill=self.c_white)
        w_w = draw.textbbox((0, 0), "WATT", font=f_b)[2]
        draw.text((438 + w_w, 178), "RATIO", font=f_b, fill=self.c_emerald_hi)

        # Eyebrow pill
        eye = thumb.get("eyebrow", episode.get("category", "")).upper()
        f_eye = self.fonts.get("bold", 34)
        ew = draw.textbbox((0, 0), eye, font=f_eye)[2] + 64
        draw_pill(
            draw,
            (self.W - ew) // 2,
            325,
            (self.W + ew) // 2,
            395,
            fill=blend_rgb(self.c_bg_dark, accent, 0.25),
            outline=accent,
            width=3,
        )
        draw_centered_text(draw, self.W // 2, 338, eye, f_eye, accent)

        # Giant Hero Impact Card
        draw_card(draw, 72, 460, self.W - 72, 1020, self.c_card, accent, radius=42, width=5, top_stripe=accent)
        hval = thumb.get("hero_value", "")
        f_hv = fit_single_line_font(draw, hval, self.fonts, "bold", 220, 120, 860)
        draw_centered_text(draw, self.W // 2, 535, hval, f_hv, accent)

        hlbl = thumb.get("hero_label", "").upper()
        f_hl = fit_single_line_font(draw, hlbl, self.fonts, "bold", 44, 30, 860)
        draw_pill(
            draw,
            130,
            830,
            self.W - 130,
            920,
            fill=blend_rgb(self.c_bg_deep, accent, 0.28),
            outline=accent,
            width=3,
        )
        draw_centered_text(draw, self.W // 2, 848, hlbl, f_hl, self.c_white)

        # Bold Headline below hero card
        headline = thumb.get("headline", episode["short_title"])
        f_hd = self.fonts.get("bold", 80)
        lines = wrap_text(draw, headline, f_hd, max_width=920)
        if len(lines) > 3:
            f_hd = self.fonts.get("bold", 66)
            lines = wrap_text(draw, headline, f_hd, max_width=920)
        hy = 1095
        for line in lines[:3]:
            draw_centered_text(draw, self.W // 2, hy, line, f_hd, self.c_white)
            hy += int(f_hd.size * 1.18)

        # Bottom Emerald Tagline Bar
        lang = episode.get("lang", "en")
        tagline = self.config["brand"].get(f"tagline_{lang}", "Real Wattage. Real Bill Math.")
        draw_pill(draw, 160, 1460, self.W - 160, 1545, fill=self.c_emerald, outline=self.c_emerald_hi, width=3)
        f_tg = fit_single_line_font(draw, tagline.upper(), self.fonts, "bold", 34, 24, 700)
        draw_centered_text(draw, self.W // 2, 1482, tagline.upper(), f_tg, self.c_bg_deep)

        img.save(out_png, format="PNG", optimize=True)
        return out_png

    # -----------------------------------------------------------------------
    # Full Episode Render Pipeline (Pipe RGB24 -> FFmpeg + ASS + Audio)
    # -----------------------------------------------------------------------
    def render_episode_video(
        self,
        episode: dict[str, Any],
        scene_timings: list[dict[str, Any]],
        total_duration: float,
        audio_m4a: Path,
        ass_path: Path,
        out_mp4: Path,
    ) -> Path:
        """Render all animated frames at 30fps, pipe to FFmpeg, burn ASS captions, and mux audio."""
        vid_cfg = self.config["video"]
        crf = str(vid_cfg.get("crf", 19))
        preset = str(vid_cfg.get("preset", "medium"))
        trans_sec = float(vid_cfg.get("transition_sec", 0.25))

        total_frames = max(1, int(math.ceil(total_duration * self.fps)))
        episode_dir = out_mp4.parent

        # Run FFmpeg with cwd=episode_dir so ass=captions.ass needs zero Windows path escaping
        cmd = [
            "ffmpeg", "-y",
            "-loglevel", "warning",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-pix_fmt", "rgb24",
            "-s", f"{self.W}x{self.H}",
            "-r", str(self.fps),
            "-i", "pipe:0",
            "-i", str(audio_m4a.name),
            "-vf", f"ass={ass_path.name}",
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "libx264",
            "-crf", crf,
            "-preset", preset,
            "-pix_fmt", "yuv420p",
            "-profile:v", "high",
            "-level", "4.2",
            "-c:a", "copy",
            "-movflags", "+faststart",
            "-shortest",
            str(out_mp4.name),
        ]

        ffmpeg_log = episode_dir / "_ffmpeg_render.log"
        scenes = episode["scenes"]
        prev_scene_last_frame: Image.Image | None = None
        last_scene_idx = 0

        with ffmpeg_log.open("wb") as log_fh:
            proc = subprocess.Popen(
                cmd,
                cwd=str(episode_dir),
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=log_fh,
            )

            try:
                assert proc.stdin is not None
                for frame_idx in range(total_frames):
                    t_global = frame_idx / self.fps

                    # Locate active scene
                    scene_idx = len(scene_timings) - 1
                    for i, st in enumerate(scene_timings):
                        if t_global < st["end"]:
                            scene_idx = i
                            break

                    st = scene_timings[scene_idx]
                    t_local = max(0.0, t_global - st["start"])

                    # When transitioning to a new scene, snapshot final frame of previous scene
                    if scene_idx != last_scene_idx:
                        prev_st = scene_timings[last_scene_idx]
                        prev_scene_last_frame = self.render_scene_frame(
                            episode=episode,
                            scene=scenes[last_scene_idx],
                            t_local=max(0.0, prev_st["duration"]),
                            t_global=t_global,
                            total_duration=total_duration,
                            scene_timings=scene_timings,
                        )
                        last_scene_idx = scene_idx

                    curr_frame = self.render_scene_frame(
                        episode=episode,
                        scene=scenes[scene_idx],
                        t_local=t_local,
                        t_global=t_global,
                        total_duration=total_duration,
                        scene_timings=scene_timings,
                    )

                    # Smooth crossfade on scene entrance
                    if scene_idx > 0 and prev_scene_last_frame is not None and t_local < trans_sec:
                        alpha = ease_out_cubic(t_local / trans_sec)
                        out_frame = Image.blend(prev_scene_last_frame, curr_frame, alpha)
                    else:
                        out_frame = curr_frame

                    proc.stdin.write(out_frame.tobytes())

                proc.stdin.close()
            except BrokenPipeError:
                pass

            ret = proc.wait()

        if ret != 0:
            err_text = ffmpeg_log.read_text(encoding="utf-8", errors="replace") if ffmpeg_log.exists() else ""
            raise RuntimeError(
                f"FFmpeg video render failed (exit {ret}):\n{err_text}"
            )

        return out_mp4
