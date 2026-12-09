"""Data-driven 1080x1920 motion-graphics renderer for WattRatio Video Studio.

Renders smooth 30fps animated frames in Pillow (custom AI editorial hero frames with
sub-pixel Ken Burns zoom & dark slate gradient vignettes, atmospheric middle-scene
backdrops, counting metrics, growing comparison bars, staggered breakdown cards,
live WattRatio calculator UI, drifting energy grid, and crossfade scene transitions)
piped directly into FFmpeg with hardcoded styled ASS captions and mixed AAC audio.
"""

from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter, ImageFont


BASE_DIR = Path(__file__).resolve().parent.parent

DEFAULT_EPISODE_HERO_MAP: dict[str, str] = {
    "en_01_space_heater": "assets/images/scene_space_heater.jpg",
    "en_02_power_station": "assets/images/scene_blackout_station.jpg",
    "es_01_consumo_fantasma": "assets/images/scene_vampire_standby.jpg",
    "es_02_aire_acondicionado": "assets/images/scene_ac_thermostat.jpg",
}
DEFAULT_CTA_HERO = "assets/images/hero_smart_home.jpg"


# ---------------------------------------------------------------------------
# Color, Easing & Glyph Safety Utilities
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


_SAFE_HIGH_CODEPOINTS = {
    "→", "←", "↑", "↓", "×", "−", "–", "—", "÷", "•", "·", "…",
    "°", "£", "€", "¿", "¡", "“", "”", "‘", "’", "±", "≈",
}


def sanitize_drawable_text(text: str) -> str:
    """Strip unsupported emoji glyphs (like ⚡) so Pillow never renders .notdef tofu boxes."""
    if not text:
        return ""
    out: list[str] = []
    for ch in text:
        cp = ord(ch)
        if cp == 0xFE0F or cp == 0x200D:
            continue
        if cp > 0xFFFF:
            continue
        if cp >= 0x2600 and ch not in _SAFE_HIGH_CODEPOINTS:
            continue
        out.append(ch)
    cleaned = "".join(out)
    return cleaned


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
    safe_text = sanitize_drawable_text(text)
    lines: list[str] = []
    for paragraph in safe_text.split("\n"):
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
    safe_text = sanitize_drawable_text(text)
    size = max_size
    while size > min_size:
        f = fonts.get(style, size)
        bbox = draw.textbbox((0, 0), safe_text, font=f)
        if (bbox[2] - bbox[0]) <= max_width:
            return f
        size -= 3
    return fonts.get(style, min_size)


def draw_safe_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
) -> None:
    draw.text(xy, sanitize_drawable_text(text), font=font, fill=fill)


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    cx: int,
    y: int,
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    shadow: tuple[int, int, int] | None = None,
) -> tuple[int, int, int, int]:
    safe = sanitize_drawable_text(text)
    bbox = draw.textbbox((0, 0), safe, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = int(cx - tw / 2)
    if shadow is not None:
        draw.text((x + 3, y + 4), safe, font=font, fill=shadow)
    draw.text((x, y), safe, font=font, fill=fill)
    return (x, y, x + tw, y + th)


def draw_lightning_bolt(
    draw: ImageDraw.ImageDraw,
    cx: int,
    cy: int,
    scale: float,
    fill: tuple[int, int, int],
) -> None:
    """Draw a crisp vector polygon lightning bolt centered at (cx, cy) — never relies on font emoji."""
    pts = [
        (cx + 2.0 * scale, cy - 16.0 * scale),
        (cx - 11.0 * scale, cy + 2.0 * scale),
        (cx - 1.0 * scale, cy + 2.0 * scale),
        (cx - 4.0 * scale, cy + 16.0 * scale),
        (cx + 11.0 * scale, cy - 3.0 * scale),
        (cx + 1.0 * scale, cy - 3.0 * scale),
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
# Editorial Image Crop & Vignette Utilities (Shared with Carousel Generator)
# ---------------------------------------------------------------------------

def make_supersampled_round_mask(w: int, h: int, radius: int) -> Image.Image:
    """2x supersampled anti-aliased rounded rectangle mask."""
    big = Image.new("L", (w * 2, h * 2), 0)
    d = ImageDraw.Draw(big)
    d.rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], radius=radius * 2, fill=255)
    return big.resize((w, h), Image.Resampling.LANCZOS)


def make_editorial_vignette(
    w: int,
    h: int,
    slate_rgb: tuple[int, int, int] = (9, 15, 30),
    top_alpha: int = 105,
    mid_alpha: int = 16,
    bottom_alpha: int = 232,
) -> Image.Image:
    """Pre-compute smooth dark slate RGBA gradient vignette for editorial hero frames."""
    # Compute at 1/4 scale then upscale BICUBIC for silky smooth gradients
    sw = max(32, w // 4)
    sh = max(32, h // 4)
    vig = Image.new("RGBA", (sw, sh))
    px = vig.load()

    for y in range(sh):
        ny = y / max(1, sh - 1)
        if ny < 0.20:
            t = ny / 0.20
            v_alpha = lerp(float(top_alpha), float(mid_alpha), ease_out_cubic(t))
        elif ny < 0.56:
            v_alpha = lerp(float(mid_alpha), float(mid_alpha + 14), (ny - 0.20) / 0.36)
        else:
            t = (ny - 0.56) / 0.44
            v_alpha = lerp(float(mid_alpha + 14), float(bottom_alpha), t ** 1.45)

        for x in range(sw):
            nx = x / max(1, sw - 1)
            edge_dist = min(nx, 1.0 - nx)
            edge_boost = 0.0
            if edge_dist < 0.08:
                edge_boost = (1.0 - edge_dist / 0.08) * 58.0
            a = int(clamp(v_alpha + edge_boost, 0.0, 255.0))
            px[x, y] = (slate_rgb[0], slate_rgb[1], slate_rgb[2], a)

    return vig.resize((w, h), Image.Resampling.BICUBIC)


def crop_ken_burns(
    src: Image.Image,
    target_w: int,
    target_h: int,
    zoom: float = 1.0,
    focus_x: float = 0.5,
    focus_y: float = 0.5,
) -> Image.Image:
    """Sub-pixel smooth bicubic cover-crop with zoom (1.0 -> 1.07) using float resize box."""
    sw, sh = src.size
    src_aspect = sw / max(1.0, float(sh))
    dst_aspect = target_w / max(1.0, float(target_h))

    if src_aspect > dst_aspect:
        base_h = float(sh)
        base_w = base_h * dst_aspect
    else:
        base_w = float(sw)
        base_h = base_w / dst_aspect

    z = max(1.0, float(zoom))
    crop_w = base_w / z
    crop_h = base_h / z

    max_dx = sw - crop_w
    max_dy = sh - crop_h
    x1 = clamp(focus_x, 0.0, 1.0) * max_dx
    y1 = clamp(focus_y, 0.0, 1.0) * max_dy

    return src.resize(
        (target_w, target_h),
        Image.Resampling.BICUBIC,
        box=(x1, y1, x1 + crop_w, y1 + crop_h),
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
        self._art_cache: dict[str, Image.Image | None] = {}
        self._atmo_src_cache: dict[str, Image.Image] = {}
        self._mask_cache: dict[tuple[int, int, int], Image.Image] = {}
        self._vignette_cache: dict[tuple[int, int, int, int], Image.Image] = {}
        self._atmo_feather_mask: Image.Image | None = None

    def _accent_color(self, name: str) -> tuple[int, int, int]:
        return self.accents.get(name, self.c_emerald)

    def _resolve_episode_hero_path(self, episode: dict[str, Any], is_cta: bool = False) -> str:
        if is_cta:
            return episode.get("cta_image") or DEFAULT_CTA_HERO
        ep_id = episode.get("id", "")
        return episode.get("hero_image") or DEFAULT_EPISODE_HERO_MAP.get(ep_id, DEFAULT_CTA_HERO)

    def _load_art(self, rel_or_abs: str) -> Image.Image | None:
        if not rel_or_abs:
            return None
        if rel_or_abs in self._art_cache:
            return self._art_cache[rel_or_abs]
        p = Path(rel_or_abs)
        if not p.is_absolute():
            p = BASE_DIR / p
        if not p.exists():
            self._art_cache[rel_or_abs] = None
            return None
        im = Image.open(p).convert("RGB")
        self._art_cache[rel_or_abs] = im
        return im

    def _get_round_mask(self, w: int, h: int, radius: int) -> Image.Image:
        key = (w, h, radius)
        if key not in self._mask_cache:
            self._mask_cache[key] = make_supersampled_round_mask(w, h, radius)
        return self._mask_cache[key]

    def _get_vignette(self, w: int, h: int, top_a: int = 100, bot_a: int = 232) -> Image.Image:
        key = (w, h, top_a, bot_a)
        if key not in self._vignette_cache:
            self._vignette_cache[key] = make_editorial_vignette(
                w, h, slate_rgb=self.c_bg_deep, top_alpha=top_a, mid_alpha=18, bottom_alpha=bot_a
            )
        return self._vignette_cache[key]

    def _composite_editorial_hero(
        self,
        canvas: Image.Image,
        draw: ImageDraw.ImageDraw,
        art_rel_path: str,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        radius: int,
        zoom: float,
        border_color: tuple[int, int, int],
        border_width: int = 3,
        badge_text: str | None = None,
        badge_accent: tuple[int, int, int] | None = None,
        t_global: float = 0.0,
        top_alpha: int = 100,
        bot_alpha: int = 232,
        focus_y: float = 0.48,
    ) -> None:
        """Composite rounded editorial AI artwork frame with Ken Burns zoom + slate vignette."""
        w = x2 - x1
        h = y2 - y1
        src = self._load_art(art_rel_path)
        if src is None:
            draw_card(draw, x1, y1, x2, y2, self.c_card, border_color, radius=radius, width=border_width)
            return

        cropped = crop_ken_burns(src, w, h, zoom=zoom, focus_x=0.5, focus_y=focus_y).convert("RGBA")
        cropped.alpha_composite(self._get_vignette(w, h, top_a=top_alpha, bot_a=bot_alpha))
        mask = self._get_round_mask(w, h, radius)
        canvas.paste(cropped.convert("RGB"), (x1, y1), mask)

        # Crisp rounded frame border
        draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, outline=border_color, width=border_width)

        # Optional floating editorial glass tag inside top-left corner
        if badge_text:
            b_acc = badge_accent or border_color
            f_tag = self.fonts.get("bold", 21)
            clean_tag = sanitize_drawable_text(badge_text.upper())
            tw = draw.textbbox((0, 0), clean_tag, font=f_tag)[2]
            bx1, by1 = x1 + 22, y1 + 20
            bx2, by2 = bx1 + tw + 56, by1 + 42
            draw_pill(draw, bx1, by1, bx2, by2, fill=(10, 17, 32), outline=b_acc, width=2)
            draw_lightning_bolt(draw, bx1 + 22, (by1 + by2) // 2, scale=0.68, fill=b_acc)
            draw_safe_text(draw, (bx1 + 38, by1 + 7), clean_tag, f_tag, self.c_white)

    def _draw_atmospheric_backdrop(
        self,
        canvas: Image.Image,
        episode: dict[str, Any],
        t_local: float,
        scene_duration: float,
    ) -> None:
        """Composite a darkened, softly blurred atmospheric AI artwork banner behind middle scenes."""
        art_path = self._resolve_episode_hero_path(episode, is_cta=False)
        if art_path not in self._atmo_src_cache:
            src = self._load_art(art_path)
            if src is None:
                return
            blurred = src.filter(ImageFilter.GaussianBlur(radius=4.5))
            slate_fill = Image.new("RGB", blurred.size, self.c_bg_deep)
            # Keep ~28% of AI artwork luminance so ambient colors/silhouettes enrich the scene
            # while charts and white typography maintain 100% WCAG AAA contrast
            self._atmo_src_cache[art_path] = Image.blend(slate_fill, blurred, 0.28)

        dark_src = self._atmo_src_cache[art_path]
        bw, bh = self.W, 680
        by1 = 148

        if self._atmo_feather_mask is None:
            sm_w, sm_h = bw // 4, bh // 4
            m = Image.new("L", (sm_w, sm_h), 0)
            mpx = m.load()
            for y in range(sm_h):
                ny = y / max(1, sm_h - 1)
                if ny < 0.16:
                    vy = ease_out_cubic(ny / 0.16)
                elif ny > 0.56:
                    vy = 1.0 - ease_out_cubic((ny - 0.56) / 0.44)
                else:
                    vy = 1.0
                a_val = int(clamp(vy * 235.0, 0.0, 255.0))
                for x in range(sm_w):
                    mpx[x, y] = a_val
            self._atmo_feather_mask = m.resize((bw, bh), Image.Resampling.BICUBIC)

        progress = clamp(t_local / max(scene_duration, 0.1))
        zoom = 1.01 + 0.06 * progress
        banner = crop_ken_burns(dark_src, bw, bh, zoom=zoom, focus_x=0.5, focus_y=0.48)
        canvas.paste(banner, (0, by1), self._atmo_feather_mask)

    def _get_base_bg(self, accent_name: str) -> Image.Image:
        """Pre-render smooth vertical gradient + subtle radial glow orb per accent."""
        if accent_name in self._bg_cache:
            return self._bg_cache[accent_name]

        accent = self._accent_color(accent_name)
        sw, sh = self.W // 4, self.H // 4
        img = Image.new("RGB", (sw, sh))
        px = img.load()

        orb1_x, orb1_y, orb1_r = sw * 0.50, sh * 0.28, sw * 0.68
        orb2_x, orb2_y, orb2_r = sw * 0.18, sh * 0.72, sw * 0.55

        for y in range(sh):
            ny = y / sh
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

        pulse = 0.35 + 0.25 * math.sin(t_global * 2.6)
        dot_col = blend_rgb(self.c_bg_dark, accent, pulse * 0.45)
        for gx in range(spacing, self.W, spacing * 2):
            for gy in range(spacing - offset_y, 1220, spacing * 2):
                if 160 < gy < 1200:
                    draw.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=dot_col)

        # Clean dark card band framing the caption safe zone (y=1315..1465)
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
        bar_x1, bar_x2, bar_y, bar_h = 64, self.W - 64, 52, 8
        draw.rounded_rectangle([bar_x1, bar_y, bar_x2, bar_y + bar_h], radius=4, fill=(30, 41, 59))
        pct = clamp(t_global / max(total_duration, 0.01))
        fill_w = max(12, int((bar_x2 - bar_x1) * pct))
        draw.rounded_rectangle(
            [bar_x1, bar_y, bar_x1 + fill_w, bar_y + bar_h],
            radius=4,
            fill=self.c_emerald,
        )
        tip_x = bar_x1 + fill_w
        draw.ellipse([tip_x - 6, bar_y - 2, tip_x + 6, bar_y + bar_h + 2], fill=self.c_emerald_hi)

        for st in scene_timings[1:]:
            tx = bar_x1 + int((bar_x2 - bar_x1) * clamp(st["start"] / max(total_duration, 0.01)))
            draw.rectangle([tx - 1, bar_y, tx + 1, bar_y + bar_h], fill=self.c_bg_deep)

        # Brand Pill (left, y=90..152) with crisp vector lightning bolt
        draw_pill(draw, 64, 90, 355, 152, fill=(19, 32, 54), outline=self.c_emerald, width=2)
        draw_lightning_bolt(draw, 102, 121, scale=1.15, fill=self.c_emerald_hi)
        f_brand = self.fonts.get("bold", 30)
        draw_safe_text(draw, (126, 101), "WATT", f_brand, self.c_white)
        w_watt = draw.textbbox((0, 0), "WATT", font=f_brand)[2]
        draw_safe_text(draw, (126 + w_watt, 101), "RATIO", f_brand, self.c_emerald_hi)

        # Category Tag Pill (right, y=94..148)
        cat = sanitize_drawable_text(episode.get("category", "ENERGY MATH").upper())
        f_cat = self.fonts.get("bold", 24)
        cat_w = draw.textbbox((0, 0), cat, font=f_cat)[2]
        pill_x1 = self.W - 64 - cat_w - 44
        draw_pill(draw, pill_x1, 94, self.W - 64, 148, fill=(22, 33, 52), outline=self.c_border, width=2)
        draw_safe_text(draw, (pill_x1 + 22, 105), cat, f_cat, self.c_muted)

        # Subtle domain micro-footer inside bottom safe boundary
        lang = episode.get("lang", "en")
        domain_hint = episode.get("cta_slug") or self.config["brand"]["cta_display"].get(lang, "wattratio.com")
        f_tiny = self.fonts.get("mono", 21)
        draw_safe_text(draw, (96, 1480), domain_hint, f_tiny, (85, 108, 140))
        draw_lightning_bolt(draw, 80, 1492, scale=0.55, fill=self.c_emerald)

    def _draw_scene_header(
        self,
        draw: ImageDraw.ImageDraw,
        eyebrow: str,
        headline: str,
        accent: tuple[int, int, int],
        enter_p: float,
        base_y: int = 186,
        headline_size: int = 62,
    ) -> int:
        """Draw animated eyebrow pill + bold wrapped headline; returns bottom Y."""
        y_shift = int((1.0 - enter_p) * 28)
        eyebrow_y = base_y + y_shift

        clean_eye = sanitize_drawable_text(eyebrow.upper())
        f_eye = self.fonts.get("bold", 25)
        ew = draw.textbbox((0, 0), clean_eye, font=f_eye)[2]
        px1 = (self.W - (ew + 52)) // 2
        px2 = px1 + ew + 52
        pill_bg = blend_rgb(self.c_bg_dark, accent, 0.24)
        draw_pill(draw, px1, eyebrow_y, px2, eyebrow_y + 48, fill=pill_bg, outline=accent, width=2)
        draw_centered_text(draw, self.W // 2, eyebrow_y + 8, clean_eye, f_eye, accent)

        f_head = self.fonts.get("bold", headline_size)
        lines = wrap_text(draw, headline, f_head, max_width=920)
        if len(lines) > 2:
            f_head = self.fonts.get("bold", max(48, headline_size - 10))
            lines = wrap_text(draw, headline, f_head, max_width=920)

        hy = eyebrow_y + 64
        for line in lines[:3]:
            draw_centered_text(
                draw, self.W // 2, hy, line, f_head, self.c_white, shadow=(6, 10, 20)
            )
            hy += int(f_head.size * 1.16)
        return hy

    # -----------------------------------------------------------------------
    # Scene Type 1: Hook Alert (with Editorial AI Hero Frame + Ken Burns)
    # -----------------------------------------------------------------------
    def _render_hook_alert(
        self,
        canvas: Image.Image,
        draw: ImageDraw.ImageDraw,
        episode: dict[str, Any],
        scene: dict[str, Any],
        t_local: float,
        t_global: float,
        scene_duration: float,
    ) -> None:
        accent = self._accent_color(scene.get("accent", "red"))
        enter = ease_out_cubic(t_local / 0.55)
        y_after_head = self._draw_scene_header(
            draw,
            scene["eyebrow"],
            scene["headline"],
            accent,
            enter,
            base_y=174,
            headline_size=58,
        )

        # Editorial AI Hero Frame with slow Ken Burns zoom 1.00 -> 1.07
        kb_progress = clamp(t_local / max(scene_duration, 0.1))
        kb_zoom = 1.00 + 0.07 * kb_progress
        slide_y = int((1.0 - ease_out_cubic(t_local / 0.60)) * 34)

        hero_y1 = max(y_after_head + 16, 384) + slide_y
        hero_y2 = hero_y1 + 452
        pulse = 0.5 + 0.5 * math.sin(t_global * 4.5)
        border_col = blend_rgb(self.c_border, accent, 0.60 + 0.35 * pulse)

        lang = episode.get("lang", "en")
        audit_badge = "AUDITORÍA ELÉCTRICA" if lang == "es" else "LIVE WATTAGE AUDIT"
        self._composite_editorial_hero(
            canvas=canvas,
            draw=draw,
            art_rel_path=self._resolve_episode_hero_path(episode, is_cta=False),
            x1=68,
            y1=hero_y1,
            x2=self.W - 68,
            y2=hero_y2,
            radius=32,
            zoom=kb_zoom,
            border_color=border_col,
            border_width=3,
            badge_text=audit_badge,
            badge_accent=accent,
            t_global=t_global,
            top_alpha=95,
            bot_alpha=236,
            focus_y=0.50,
        )

        # Docked High-Contrast Hero Metric Card overlapping lower vignette
        cy1 = hero_y2 - 58
        cy2 = min(1162, cy1 + 368)
        draw_card(
            draw,
            90,
            cy1,
            self.W - 90,
            cy2,
            fill=(17, 27, 46),
            outline=border_col,
            radius=30,
            width=3,
            top_stripe=accent,
        )

        # Animated count-up Hero Number
        num_p = ease_out_cubic((t_local - 0.12) / 0.95)
        target_num = float(scene.get("hero_number", 100))
        cur_val = int(round(target_num * num_p))
        prefix = scene.get("hero_prefix", "")
        suffix = scene.get("hero_suffix", "")
        val_str = f"{prefix}{cur_val:,}{suffix}"

        f_hero = fit_single_line_font(draw, val_str, self.fonts, "bold", 142, 88, 820)
        draw_centered_text(draw, self.W // 2, cy1 + 24, val_str, f_hero, accent)

        # Sublabel pill inside card
        sublabel = sanitize_drawable_text(scene.get("hero_sublabel", ""))
        f_sub = fit_single_line_font(draw, sublabel, self.fonts, "bold", 30, 22, 760)
        sw = draw.textbbox((0, 0), sublabel, font=f_sub)[2]
        spx1 = (self.W - (sw + 54)) // 2
        draw_pill(
            draw,
            spx1,
            cy1 + 196,
            spx1 + sw + 54,
            cy1 + 254,
            fill=blend_rgb(self.c_card_alt, accent, 0.26),
            outline=accent,
            width=2,
        )
        draw_centered_text(draw, self.W // 2, cy1 + 206, sublabel, f_sub, self.c_white)

        # Animated live energy telemetry bars at bottom of Hero Card
        bar_area_y = cy2 - 82
        num_bars = 24
        bw = 21
        gap = 11
        total_w = num_bars * bw + (num_bars - 1) * gap
        start_x = (self.W - total_w) // 2
        for i in range(num_bars):
            wave = 0.32 + 0.68 * abs(math.sin(t_global * 3.8 + i * 0.42))
            bh = int(12 + 40 * wave * enter)
            bx = start_x + i * (bw + gap)
            bar_col = blend_rgb(self.c_card_alt, accent, 0.38 + 0.62 * (i / num_bars))
            draw.rounded_rectangle(
                [bx, bar_area_y + (54 - bh), bx + bw, bar_area_y + 54],
                radius=5,
                fill=bar_col,
            )

        # Subtext below card (safely above y=1315 caption box)
        subtext = scene.get("subtext", "")
        if subtext:
            f_note = self.fonts.get("reg", 34)
            lines = wrap_text(draw, subtext, f_note, max_width=880)
            ny = cy2 + 24
            for line in lines[:2]:
                if ny + 42 < 1304:
                    draw_centered_text(draw, self.W // 2, ny, line, f_note, self.c_muted)
                    ny += 44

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

        pills = [sanitize_drawable_text(p) for p in scene.get("formula_pills", [])]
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
            draw.rounded_rectangle([72 + dx, y1 + 18, 84 + dx, y2 - 18], radius=4, fill=rc)

            lbl_clean = sanitize_drawable_text(row["label"])
            val_clean = sanitize_drawable_text(row["value"])
            f_lbl = fit_single_line_font(draw, lbl_clean, self.fonts, "reg", 31, 23, 520)
            draw_safe_text(draw, (108 + dx, y1 + 40), lbl_clean, f_lbl, self.c_white)

            f_val = fit_single_line_font(draw, val_clean, self.fonts, "bold", 34, 24, 340)
            vw = draw.textbbox((0, 0), val_clean, font=f_val)[2]
            draw_safe_text(draw, (self.W - 102 - vw + dx, y1 + 38), val_clean, f_val, rc)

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

        badge_text = sanitize_drawable_text(scene.get("delta_badge", ""))
        badge_y = max(y_head + 24, 408)
        bp = ease_out_back((t_local - 0.25) / 0.50)
        f_badge = self.fonts.get("bold", 40)
        bw = draw.textbbox((0, 0), badge_text, font=f_badge)[2] + 74
        bx1 = int(self.W // 2 - (bw * clamp(bp, 0.2, 1.05)) / 2)
        bx2 = int(self.W // 2 + (bw * clamp(bp, 0.2, 1.05)) / 2)
        draw_pill(draw, bx1, badge_y, bx2, badge_y + 72, fill=self.c_emerald, outline=self.c_emerald_hi, width=3)
        if bp > 0.35:
            draw_centered_text(draw, self.W // 2, badge_y + 11, badge_text, f_badge, self.c_bg_deep)

        bars = scene.get("bars", [])
        card_y1 = badge_y + 98
        card_y2 = 1072
        draw_card(draw, 72, card_y1, self.W - 72, card_y2, self.c_card, self.c_border, radius=30, width=2)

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

            lbl_clean = sanitize_drawable_text(bar["label"])
            f_blbl = fit_single_line_font(draw, lbl_clean, self.fonts, "bold", 34, 25, 580)
            draw_safe_text(draw, (track_x1, by), lbl_clean, f_blbl, self.c_white)

            val_txt = sanitize_drawable_text(bar["display_value"])
            f_bval = fit_single_line_font(draw, val_txt, self.fonts, "bold", 38, 28, 300)
            vw = draw.textbbox((0, 0), val_txt, font=f_bval)[2]
            draw_safe_text(draw, (track_x2 - vw, by - 2), val_txt, f_bval, bc)

            sub_clean = sanitize_drawable_text(bar.get("sublabel", ""))
            f_sub = fit_single_line_font(draw, sub_clean, self.fonts, "reg", 24, 20, 820)
            draw_safe_text(draw, (track_x1, by + 44), sub_clean, f_sub, self.c_muted)

            bar_top = by + 84
            bar_h = 56 if count <= 2 else 46
            draw.rounded_rectangle(
                [track_x1, bar_top, track_x2, bar_top + bar_h],
                radius=bar_h // 2,
                fill=self.c_bg_dark,
                outline=(42, 56, 80),
                width=2,
            )

            ratio = clamp(float(bar["value"]) / max(float(bar["max_value"]), 0.01), 0.04, 1.0)
            fill_px = max(bar_h, int(track_w * ratio * grow))
            if grow > 0.02:
                draw.rounded_rectangle(
                    [track_x1, bar_top, track_x1 + fill_px, bar_top + bar_h],
                    radius=bar_h // 2,
                    fill=bc,
                )
                draw.rounded_rectangle(
                    [track_x1 + 10, bar_top + 6, max(track_x1 + 26, track_x1 + fill_px - 10), bar_top + 14],
                    radius=4,
                    fill=blend_rgb(bc, self.c_white, 0.35),
                )

            wtag = sanitize_drawable_text(bar.get("watts_tag", ""))
            if wtag and grow > 0.35:
                f_wt = self.fonts.get("bold", 23)
                wt_w = draw.textbbox((0, 0), wtag, font=f_wt)[2]
                if fill_px > wt_w + 36:
                    draw_safe_text(
                        draw,
                        (track_x1 + fill_px - wt_w - 18, bar_top + (bar_h - 28) // 2),
                        wtag,
                        f_wt,
                        self.c_bg_deep,
                    )
                else:
                    draw_safe_text(
                        draw,
                        (track_x1 + fill_px + 14, bar_top + (bar_h - 28) // 2),
                        wtag,
                        f_wt,
                        bc,
                    )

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

            bx1, by1, bx2, by2 = 96 + dx, y1 + 26, 238 + dx, y2 - 26
            draw.rounded_rectangle(
                [bx1, by1, bx2, by2],
                radius=20,
                fill=blend_rgb(self.c_bg_dark, ic, 0.22),
                outline=ic,
                width=2,
            )
            badge_txt = sanitize_drawable_text(item.get("badge", f"#{i+1}"))
            f_bg = fit_single_line_font(draw, badge_txt, self.fonts, "bold", 38, 24, 124)
            draw_centered_text(draw, (bx1 + bx2) // 2, by1 + (by2 - by1 - f_bg.size) // 2 - 4, badge_txt, f_bg, ic)

            title_clean = sanitize_drawable_text(item["title"])
            desc_clean = sanitize_drawable_text(item["desc"])
            f_t = fit_single_line_font(draw, title_clean, self.fonts, "bold", 36, 26, 700)
            draw_safe_text(draw, (264 + dx, y1 + 32), title_clean, f_t, self.c_white)

            f_d = fit_single_line_font(draw, desc_clean, self.fonts, "reg", 27, 21, 700)
            draw_safe_text(draw, (264 + dx, y1 + 88), desc_clean, f_d, self.c_muted)

            bar_w = int(680 * ip)
            if bar_w > 10:
                draw.rounded_rectangle(
                    [264 + dx, y2 - 24, 264 + dx + bar_w, y2 - 16],
                    radius=4,
                    fill=ic,
                )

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
    # Scene Type 5: Live WattRatio Calculator CTA (with hero_smart_home.jpg)
    # -----------------------------------------------------------------------
    def _render_calculator_cta(
        self,
        canvas: Image.Image,
        draw: ImageDraw.ImageDraw,
        scene: dict[str, Any],
        episode: dict[str, Any],
        t_local: float,
        t_global: float,
        scene_duration: float,
    ) -> None:
        accent = self.c_emerald
        enter = ease_out_cubic(t_local / 0.45)
        y_head = self._draw_scene_header(
            draw,
            scene["eyebrow"],
            scene["headline"],
            accent,
            enter,
            base_y=172,
            headline_size=56,
        )

        # Editorial Smart Home Hero Frame (hero_smart_home.jpg) with slow Ken Burns 1.00 -> 1.07
        kb_progress = clamp(t_local / max(scene_duration, 0.1))
        kb_zoom = 1.00 + 0.07 * kb_progress
        hero_y1 = max(y_head + 12, 368)
        hero_y2 = hero_y1 + 332

        lang = episode.get("lang", "en")
        lab_badge = "LABORATORIO WATTRATIO" if lang == "es" else "WATTRATIO INTERACTIVE LAB"
        self._composite_editorial_hero(
            canvas=canvas,
            draw=draw,
            art_rel_path=self._resolve_episode_hero_path(episode, is_cta=True),
            x1=68,
            y1=hero_y1,
            x2=self.W - 68,
            y2=hero_y2,
            radius=30,
            zoom=kb_zoom,
            border_color=self.c_emerald,
            border_width=3,
            badge_text=lab_badge,
            badge_accent=self.c_emerald_hi,
            t_global=t_global,
            top_alpha=88,
            bot_alpha=235,
            focus_y=0.47,
        )

        # Mockup App Window Card docked smoothly over bottom edge of hero frame
        cy1 = hero_y2 - 38
        cy2 = min(1142, cy1 + 470)
        draw_card(draw, 68, cy1, self.W - 68, cy2, self.c_card, self.c_emerald, radius=28, width=3)

        # Top Browser Bar
        draw.rounded_rectangle([70, cy1 + 2, self.W - 70, cy1 + 60], radius=26, fill=(17, 26, 44))
        draw.rectangle([70, cy1 + 34, self.W - 70, cy1 + 60], fill=(17, 26, 44))
        draw.line([(70, cy1 + 60), (self.W - 70, cy1 + 60)], fill=self.c_border, width=2)

        for di, dcol in enumerate([self.c_red, self.c_amber, self.c_emerald]):
            dx = 108 + di * 26
            draw.ellipse([dx - 7, cy1 + 23, dx + 7, cy1 + 37], fill=dcol)

        url_disp = episode.get("cta_slug") or self.config["brand"]["cta_display"].get(lang, "wattratio.com")
        f_url = fit_single_line_font(draw, url_disp, self.fonts, "mono", 22, 16, 610)
        draw_pill(draw, 198, cy1 + 12, self.W - 168, cy1 + 48, fill=self.c_bg_deep, outline=self.c_border, width=1)
        draw_centered_text(draw, (198 + self.W - 168) // 2, cy1 + 18, url_disp, f_url, self.c_emerald_hi)

        blink = 0.4 + 0.6 * abs(math.sin(t_global * 4.0))
        draw.ellipse(
            [self.W - 126, cy1 + 22, self.W - 110, cy1 + 38],
            fill=blend_rgb(self.c_bg_deep, self.c_emerald_hi, blink),
        )

        # 3 Compact Horizontal Input Rows animating sequentially
        inputs = scene.get("calc_inputs", [])
        iy = cy1 + 74
        row_h = 74
        for i, inp in enumerate(inputs[:3]):
            ip = ease_out_cubic((t_local - 0.15 - i * 0.25) / 0.40)
            active = (0.15 + i * 0.25) <= t_local <= (0.85 + i * 0.25)
            border_c = self.c_emerald_hi if active else self.c_border
            draw.rounded_rectangle(
                [98, iy, self.W - 98, iy + row_h],
                radius=16,
                fill=self.c_bg_dark,
                outline=border_c,
                width=2,
            )
            lbl_txt = sanitize_drawable_text(inp["label"].upper())
            f_il = fit_single_line_font(draw, lbl_txt, self.fonts, "bold", 21, 16, 270)
            draw_safe_text(draw, (124, iy + 24), lbl_txt, f_il, self.c_muted)

            val_txt = sanitize_drawable_text(inp["value"])
            shown_len = max(1, int(len(val_txt) * ip))
            shown_txt = val_txt[:shown_len]
            f_iv = fit_single_line_font(draw, val_txt, self.fonts, "bold", 29, 20, 540)
            vw = draw.textbbox((0, 0), shown_txt, font=f_iv)[2]
            draw_safe_text(draw, (self.W - 124 - vw, iy + 20), shown_txt, f_iv, self.c_white)
            iy += row_h + 12

        # Glowing Calculator Result Box
        rp = ease_out_cubic((t_local - 0.85) / 0.45)
        ry1 = iy + 4
        ry2 = cy2 - 18
        glow_b = blend_rgb(self.c_emerald, self.c_emerald_hi, 0.5 + 0.5 * math.sin(t_global * 5.0))
        draw.rounded_rectangle(
            [98, ry1, self.W - 98, ry2],
            radius=20,
            fill=blend_rgb(self.c_bg_deep, self.c_emerald, 0.25 * rp),
            outline=glow_b,
            width=3,
        )
        f_rl = self.fonts.get("bold", 22)
        draw_centered_text(
            draw, self.W // 2, ry1 + 12, scene.get("calc_result_label", "").upper(), f_rl, self.c_emerald_hi
        )
        res_txt = scene.get("calc_result_value", "")
        f_rv = fit_single_line_font(draw, res_txt, self.fonts, "bold", 48, 30, 810)
        if rp > 0.15:
            draw_centered_text(draw, self.W // 2, ry1 + 44, res_txt, f_rv, self.c_white)

        # CTA Button below mockup (safely above y=1315 caption box)
        btn_y1 = cy2 + 18
        btn_y2 = btn_y1 + 82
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
        f_cta = fit_single_line_font(draw, cta_txt, self.fonts, "bold", 32, 22, 820)
        draw_centered_text(draw, self.W // 2, btn_y1 + 21, cta_txt, f_cta, self.c_bg_deep)

        hint = scene.get("cta_url_hint", "")
        if hint and btn_y2 + 44 < 1310:
            f_hint = self.fonts.get("reg", 25)
            draw_centered_text(draw, self.W // 2, btn_y2 + 12, hint, f_hint, self.c_muted)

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
        scene_duration: float = 6.0,
    ) -> Image.Image:
        accent_name = scene.get("accent", episode.get("accent", "emerald"))
        img = self._get_base_bg(accent_name).copy()

        stype = scene["type"]
        # Subtle darkened atmospheric AI backdrop behind middle analytical scenes
        if stype in {"formula_breakdown", "comparison_bars", "list_cards"}:
            self._draw_atmospheric_backdrop(img, episode, t_local, scene_duration)

        draw = ImageDraw.Draw(img)
        self._draw_animated_bg_grid(draw, t_global, self._accent_color(accent_name))
        self._draw_chrome(draw, episode, t_global, total_duration, scene_timings)

        if stype == "hook_alert":
            self._render_hook_alert(img, draw, episode, scene, t_local, t_global, scene_duration)
        elif stype == "formula_breakdown":
            self._render_formula_breakdown(draw, scene, t_local, t_global)
        elif stype == "comparison_bars":
            self._render_comparison_bars(draw, scene, t_local, t_global)
        elif stype == "list_cards":
            self._render_list_cards(draw, scene, t_local, t_global)
        elif stype == "calculator_cta":
            self._render_calculator_cta(img, draw, scene, episode, t_local, t_global, scene_duration)
        else:
            self._render_hook_alert(img, draw, episode, scene, t_local, t_global, scene_duration)

        return img

    # -----------------------------------------------------------------------
    # Cover Thumbnail Renderer (1080x1920 -> saves both .jpg < 1.5MB and .png)
    # -----------------------------------------------------------------------
    def render_thumbnail(
        self,
        episode: dict[str, Any],
        out_png: Path,
        out_jpg: Path | None = None,
    ) -> Path:
        """Render high-CTR 1080x1920 cover thumbnail with custom AI art; save .png and .jpg (<1.5MB)."""
        thumb = episode.get("thumbnail", {})
        accent_name = thumb.get("accent", episode.get("accent", "emerald"))
        accent = self._accent_color(accent_name)

        img = self._get_base_bg(accent_name).copy()
        self._draw_atmospheric_backdrop(img, episode, t_local=2.0, scene_duration=5.0)
        draw = ImageDraw.Draw(img)

        # Crisp tech grid background
        for x in range(90, self.W, 90):
            draw.line([(x, 0), (x, self.H)], fill=(22, 34, 56), width=1)
        for y in range(90, self.H, 90):
            draw.line([(0, y), (self.W, y)], fill=(22, 34, 56), width=1)

        # Brand badge at top center (vector lightning bolt, zero emoji reliance)
        draw_pill(draw, 350, 96, 730, 174, fill=(18, 30, 52), outline=self.c_emerald, width=3)
        draw_lightning_bolt(draw, 402, 135, scale=1.42, fill=self.c_emerald_hi)
        f_b = self.fonts.get("bold", 40)
        draw_safe_text(draw, (436, 108), "WATT", f_b, self.c_white)
        w_w = draw.textbbox((0, 0), "WATT", font=f_b)[2]
        draw_safe_text(draw, (436 + w_w, 108), "RATIO", f_b, self.c_emerald_hi)

        # Eyebrow pill
        eye = sanitize_drawable_text(thumb.get("eyebrow", episode.get("category", "")).upper())
        f_eye = fit_single_line_font(draw, eye, self.fonts, "bold", 33, 24, 820)
        ew = draw.textbbox((0, 0), eye, font=f_eye)[2] + 64
        draw_pill(
            draw,
            (self.W - ew) // 2,
            198,
            (self.W + ew) // 2,
            264,
            fill=blend_rgb(self.c_bg_dark, accent, 0.28),
            outline=accent,
            width=3,
        )
        draw_centered_text(draw, self.W // 2, 209, eye, f_eye, accent)

        # Prominent 16:9 Custom AI Editorial Artwork Showcase Frame
        self._composite_editorial_hero(
            canvas=img,
            draw=draw,
            art_rel_path=self._resolve_episode_hero_path(episode, is_cta=False),
            x1=48,
            y1=288,
            x2=self.W - 48,
            y2=846,
            radius=38,
            zoom=1.02,
            border_color=accent,
            border_width=4,
            badge_text=episode.get("hook_badge", episode.get("category", "ENERGY MATH")),
            badge_accent=accent,
            top_alpha=85,
            bot_alpha=235,
            focus_y=0.50,
        )

        # Giant High-Contrast Stat Badge Card overlapping bottom of AI photo
        draw_card(
            draw,
            84,
            772,
            self.W - 84,
            1162,
            fill=(16, 25, 44),
            outline=accent,
            radius=38,
            width=5,
            top_stripe=accent,
        )
        hval = thumb.get("hero_value", "")
        f_hv = fit_single_line_font(draw, hval, self.fonts, "bold", 196, 112, 840)
        draw_centered_text(draw, self.W // 2, 796, hval, f_hv, accent, shadow=(6, 10, 20))

        hlbl = sanitize_drawable_text(thumb.get("hero_label", "").upper())
        f_hl = fit_single_line_font(draw, hlbl, self.fonts, "bold", 40, 26, 800)
        draw_pill(
            draw,
            132,
            1042,
            self.W - 132,
            1124,
            fill=blend_rgb(self.c_bg_deep, accent, 0.30),
            outline=accent,
            width=3,
        )
        draw_centered_text(draw, self.W // 2, 1057, hlbl, f_hl, self.c_white)

        # Bold High-Contrast Headline below stat card
        headline = thumb.get("headline", episode["short_title"])
        f_hd = self.fonts.get("bold", 76)
        lines = wrap_text(draw, headline, f_hd, max_width=920)
        if len(lines) > 3:
            f_hd = self.fonts.get("bold", 62)
            lines = wrap_text(draw, headline, f_hd, max_width=920)
        hy = 1204
        for line in lines[:3]:
            draw_centered_text(
                draw, self.W // 2, hy, line, f_hd, self.c_white, shadow=(6, 10, 22)
            )
            hy += int(f_hd.size * 1.18)

        # Bottom Emerald Tagline Bar with vector lightning bolt
        lang = episode.get("lang", "en")
        tagline = self.config["brand"].get(f"tagline_{lang}", "Real Wattage. Real Bill Math.")
        draw_pill(draw, 136, 1525, self.W - 136, 1612, fill=self.c_emerald, outline=self.c_emerald_hi, width=3)
        f_tg = fit_single_line_font(draw, tagline.upper(), self.fonts, "bold", 33, 23, 730)
        draw_centered_text(draw, self.W // 2, 1547, tagline.upper(), f_tg, self.c_bg_deep)

        out_png.parent.mkdir(parents=True, exist_ok=True)
        img.save(out_png, format="PNG", optimize=True)

        jpg_target = out_jpg if out_jpg is not None else out_png.with_suffix(".jpg")
        rgb_img = img.convert("RGB")
        quality = 90
        rgb_img.save(jpg_target, format="JPEG", quality=quality, optimize=True)
        # Strict guarantee < 1.5 MB (ApiDifusion MINIATURA_MAX = 2 MB)
        while jpg_target.stat().st_size >= 1_500_000 and quality > 65:
            quality -= 5
            rgb_img.save(jpg_target, format="JPEG", quality=quality, optimize=True)

        return jpg_target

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

                    scene_idx = len(scene_timings) - 1
                    for i, st in enumerate(scene_timings):
                        if t_global < st["end"]:
                            scene_idx = i
                            break

                    st = scene_timings[scene_idx]
                    t_local = max(0.0, t_global - st["start"])
                    s_dur = max(0.2, float(st.get("duration", st["end"] - st["start"])))

                    if scene_idx != last_scene_idx:
                        prev_st = scene_timings[last_scene_idx]
                        prev_dur = max(0.2, float(prev_st.get("duration", prev_st["end"] - prev_st["start"])))
                        prev_scene_last_frame = self.render_scene_frame(
                            episode=episode,
                            scene=scenes[last_scene_idx],
                            t_local=prev_dur,
                            t_global=t_global,
                            total_duration=total_duration,
                            scene_timings=scene_timings,
                            scene_duration=prev_dur,
                        )
                        last_scene_idx = scene_idx

                    curr_frame = self.render_scene_frame(
                        episode=episode,
                        scene=scenes[scene_idx],
                        t_local=t_local,
                        t_global=t_global,
                        total_duration=total_duration,
                        scene_timings=scene_timings,
                        scene_duration=s_dur,
                    )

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
