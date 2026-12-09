"""4:5 Facebook Editorial Carousel Generator (1080x1350) for WattRatio Video Studio.

Builds a 4-slide swipeable vertical portrait infographic carousel per episode inside
`output/<episode_id>/carousel/`:
  - slide_01_hook.jpg       : Episode AI photo upper hero + WattRatio badge + hook + swipe CTA
  - slide_02_math.jpg       : Clean kWh & regional cost breakdown card
  - slide_03_comparison.jpg : Red vs Emerald visual bar comparison + key pro tip
  - slide_04_cta.jpg        : hero_smart_home.jpg upper hero + interactive calculator callout + disclosure
  - carousel_meta.json      : Ready Facebook post caption (`texto`) + deep calculator URL + slide paths
"""

from __future__ import annotations

import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFilter

from src.visual_renderer import (
    BASE_DIR,
    DEFAULT_CTA_HERO,
    DEFAULT_EPISODE_HERO_MAP,
    FontPack,
    blend_rgb,
    clamp,
    crop_ken_burns,
    draw_card,
    draw_centered_text,
    draw_lightning_bolt,
    draw_pill,
    draw_safe_text,
    ease_out_cubic,
    fit_single_line_font,
    hex_to_rgb,
    make_editorial_vignette,
    make_supersampled_round_mask,
    sanitize_drawable_text,
    wrap_text,
)


CAROUSEL_W = 1080
CAROUSEL_H = 1350


class WattRatioCarouselGenerator:
    """Renders 1080x1350 (4:5 portrait) 4-slide editorial carousels for Facebook mobile feeds."""

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config
        self.W = CAROUSEL_W
        self.H = CAROUSEL_H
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

        self.accents = {
            "emerald": self.c_emerald,
            "amber": self.c_amber,
            "red": self.c_red,
        }
        self._bg_cache: dict[str, Image.Image] = {}
        self._art_cache: dict[str, Image.Image | None] = {}
        self._mask_cache: dict[tuple[int, int, int], Image.Image] = {}
        self._vig_cache: dict[tuple[int, int, int, int], Image.Image] = {}

    def _accent_color(self, name: str) -> tuple[int, int, int]:
        return self.accents.get(name, self.c_emerald)

    def _resolve_hero_path(self, episode: dict[str, Any], is_cta: bool = False) -> str:
        if is_cta:
            return episode.get("cta_image") or DEFAULT_CTA_HERO
        ep_id = episode.get("id", "")
        return episode.get("hero_image") or DEFAULT_EPISODE_HERO_MAP.get(ep_id, DEFAULT_CTA_HERO)

    def _resolve_cta_url(self, episode: dict[str, Any]) -> str:
        if episode.get("cta_url"):
            return str(episode["cta_url"]).strip()
        lang = episode.get("lang", "en")
        env_key = f"WATTRATIO_CTA_URL_{lang.upper()}"
        return os.environ.get(env_key) or self.config["brand"]["cta_urls"][lang]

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

    def _get_base_bg(self, accent_name: str) -> Image.Image:
        if accent_name in self._bg_cache:
            return self._bg_cache[accent_name]

        accent = self._accent_color(accent_name)
        sw, sh = self.W // 4, self.H // 4
        img = Image.new("RGB", (sw, sh))
        px = img.load()

        orb1_x, orb1_y, orb1_r = sw * 0.50, sh * 0.26, sw * 0.72
        orb2_x, orb2_y, orb2_r = sw * 0.20, sh * 0.78, sw * 0.58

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
                g2 = max(0.0, 1.0 - d2) ** 2.4 * 0.11

                r = min(255, int(base[0] + accent[0] * g1 + self.c_emerald[0] * g2))
                g = min(255, int(base[1] + accent[1] * g1 + self.c_emerald[1] * g2))
                b = min(255, int(base[2] + accent[2] * g1 + self.c_emerald[2] * g2))
                px[x, y] = (r, g, b)

        full = img.resize((self.W, self.H), Image.Resampling.BICUBIC)
        self._bg_cache[accent_name] = full
        return full

    def _apply_atmospheric_wash(self, canvas: Image.Image, art_rel: str) -> None:
        src = self._load_art(art_rel)
        if src is None:
            return
        blurred = src.filter(ImageFilter.GaussianBlur(radius=5.0))
        dark = Image.blend(Image.new("RGB", blurred.size, self.c_bg_deep), blurred, 0.25)
        bw, bh = self.W, 560
        cropped = crop_ken_burns(dark, bw, bh, zoom=1.04)

        sm_w, sm_h = bw // 4, bh // 4
        mask_sm = Image.new("L", (sm_w, sm_h), 0)
        mpx = mask_sm.load()
        for y in range(sm_h):
            ny = y / max(1, sm_h - 1)
            if ny < 0.18:
                vy = ease_out_cubic(ny / 0.18)
            elif ny > 0.55:
                vy = 1.0 - ease_out_cubic((ny - 0.55) / 0.45)
            else:
                vy = 1.0
            a = int(clamp(vy * 225.0, 0.0, 255.0))
            for x in range(sm_w):
                mpx[x, y] = a
        mask = mask_sm.resize((bw, bh), Image.Resampling.BICUBIC)
        canvas.paste(cropped, (0, 100), mask)

    def _composite_hero_photo(
        self,
        canvas: Image.Image,
        draw: ImageDraw.ImageDraw,
        art_rel: str,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        radius: int,
        border_col: tuple[int, int, int],
        badge_text: str | None = None,
        zoom: float = 1.02,
        focus_y: float = 0.50,
    ) -> None:
        w, h = x2 - x1, y2 - y1
        src = self._load_art(art_rel)
        if src is None:
            draw_card(draw, x1, y1, x2, y2, self.c_card, border_col, radius=radius, width=4)
            return

        cropped = crop_ken_burns(src, w, h, zoom=zoom, focus_x=0.5, focus_y=focus_y).convert("RGBA")
        vkey = (w, h, 88, 236)
        if vkey not in self._vig_cache:
            self._vig_cache[vkey] = make_editorial_vignette(
                w, h, slate_rgb=self.c_bg_deep, top_alpha=88, mid_alpha=14, bottom_alpha=236
            )
        cropped.alpha_composite(self._vig_cache[vkey])

        mkey = (w, h, radius)
        if mkey not in self._mask_cache:
            self._mask_cache[mkey] = make_supersampled_round_mask(w, h, radius)
        canvas.paste(cropped.convert("RGB"), (x1, y1), self._mask_cache[mkey])
        draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, outline=border_col, width=4)

        if badge_text:
            clean_b = sanitize_drawable_text(badge_text.upper())
            f_b = self.fonts.get("bold", 22)
            tw = draw.textbbox((0, 0), clean_b, font=f_b)[2]
            bx1, by1 = x1 + 24, y1 + 22
            bx2, by2 = bx1 + tw + 60, by1 + 46
            draw_pill(draw, bx1, by1, bx2, by2, fill=(10, 17, 32), outline=border_col, width=2)
            draw_lightning_bolt(draw, bx1 + 24, (by1 + by2) // 2, scale=0.72, fill=border_col)
            draw_safe_text(draw, (bx1 + 42, by1 + 9), clean_b, f_b, self.c_white)

    def _new_slide_canvas(
        self,
        episode: dict[str, Any],
        accent_name: str,
        slide_num: int,
        total_slides: int = 4,
        with_wash: bool = False,
    ) -> tuple[Image.Image, ImageDraw.ImageDraw]:
        img = self._get_base_bg(accent_name).copy()
        if with_wash:
            self._apply_atmospheric_wash(img, self._resolve_hero_path(episode, is_cta=False))

        draw = ImageDraw.Draw(img)
        for x in range(90, self.W, 90):
            draw.line([(x, 0), (x, self.H)], fill=(21, 33, 55), width=1)
        for y in range(90, self.H, 90):
            draw.line([(0, y), (self.W, y)], fill=(21, 33, 55), width=1)

        # 4-segment story progress bar at top (y=24..32)
        seg_gap = 12
        bar_x1, bar_x2 = 56, self.W - 56
        seg_w = ((bar_x2 - bar_x1) - seg_gap * (total_slides - 1)) // total_slides
        for idx in range(total_slides):
            sx1 = bar_x1 + idx * (seg_w + seg_gap)
            sx2 = sx1 + seg_w
            is_done = (idx + 1) <= slide_num
            col = self.c_emerald_hi if (idx + 1) == slide_num else (self.c_emerald if is_done else (30, 42, 62))
            draw.rounded_rectangle([sx1, 24, sx2, 32], radius=4, fill=col)

        # WattRatio Brand Badge (left, y=48..106) — crisp vector lightning bolt
        draw_pill(draw, 56, 48, 342, 106, fill=(18, 30, 52), outline=self.c_emerald, width=2)
        draw_lightning_bolt(draw, 93, 77, scale=1.10, fill=self.c_emerald_hi)
        f_brand = self.fonts.get("bold", 29)
        draw_safe_text(draw, (118, 58), "WATT", f_brand, self.c_white)
        w_w = draw.textbbox((0, 0), "WATT", font=f_brand)[2]
        draw_safe_text(draw, (118 + w_w, 58), "RATIO", f_brand, self.c_emerald_hi)

        # Slide Counter Pill (far right) + Category Pill
        cnt_txt = f"0{slide_num} / 0{total_slides}"
        f_cnt = self.fonts.get("mono", 22)
        cw = draw.textbbox((0, 0), cnt_txt, font=f_cnt)[2]
        cx1 = self.W - 56 - cw - 36
        draw_pill(draw, cx1, 51, self.W - 56, 103, fill=(19, 31, 52), outline=self.c_emerald, width=2)
        draw_safe_text(draw, (cx1 + 18, 63), cnt_txt, f_cnt, self.c_emerald_hi)

        cat = sanitize_drawable_text(episode.get("category", "ENERGY MATH").upper())
        f_cat = self.fonts.get("bold", 21)
        cat_w = draw.textbbox((0, 0), cat, font=f_cat)[2]
        cat_x2 = cx1 - 12
        cat_x1 = cat_x2 - cat_w - 38
        if cat_x1 > 356:
            draw_pill(draw, cat_x1, 52, cat_x2, 102, fill=(22, 33, 52), outline=self.c_border, width=2)
            draw_safe_text(draw, (cat_x1 + 19, 63), cat, f_cat, self.c_muted)

        return img, draw

    @staticmethod
    def _find_scene(episode: dict[str, Any], scene_type: str, fallback_idx: int) -> dict[str, Any]:
        for s in episode.get("scenes", []):
            if s.get("type") == scene_type:
                return s
        scenes = episode.get("scenes", [])
        return scenes[min(fallback_idx, len(scenes) - 1)]

    @staticmethod
    def _save_jpeg(img: Image.Image, out_jpg: Path, quality: int = 92) -> Path:
        out_jpg.parent.mkdir(parents=True, exist_ok=True)
        rgb = img.convert("RGB")
        q = quality
        rgb.save(out_jpg, format="JPEG", quality=q, optimize=True)
        while out_jpg.stat().st_size >= 1_500_000 and q > 65:
            q -= 5
            rgb.save(out_jpg, format="JPEG", quality=q, optimize=True)
        return out_jpg

    # -----------------------------------------------------------------------
    # Slide 1: Hook (Episode AI Photo Upper Hero + Hook Headline + Swipe CTA)
    # -----------------------------------------------------------------------
    def render_slide_01_hook(self, episode: dict[str, Any], out_jpg: Path) -> Path:
        hook = self._find_scene(episode, "hook_alert", 0)
        accent_name = hook.get("accent", episode.get("accent", "red"))
        accent = self._accent_color(accent_name)
        lang = episode.get("lang", "en")

        img, draw = self._new_slide_canvas(episode, accent_name, slide_num=1)

        # Upper Editorial Hero Frame (16:9 ratio preserves full custom AI composition)
        self._composite_hero_photo(
            canvas=img,
            draw=draw,
            art_rel=self._resolve_hero_path(episode, is_cta=False),
            x1=56,
            y1=126,
            x2=self.W - 56,
            y2=662,
            radius=34,
            border_col=accent,
            badge_text=hook.get("eyebrow", episode.get("hook_badge", "ENERGY ALERT")),
            zoom=1.02,
            focus_y=0.50,
        )

        # Docked High-Impact Hero Metric Card
        draw_card(
            draw,
            88,
            596,
            self.W - 88,
            856,
            fill=(16, 25, 44),
            outline=accent,
            radius=30,
            width=4,
            top_stripe=accent,
        )
        target_num = int(round(float(hook.get("hero_number", 100))))
        val_str = f"{hook.get('hero_prefix', '')}{target_num:,}{hook.get('hero_suffix', '')}"
        f_hero = fit_single_line_font(draw, val_str, self.fonts, "bold", 132, 84, 820)
        draw_centered_text(draw, self.W // 2, 608, val_str, f_hero, accent, shadow=(6, 10, 20))

        sublabel = sanitize_drawable_text(hook.get("hero_sublabel", "").upper())
        f_sub = fit_single_line_font(draw, sublabel, self.fonts, "bold", 29, 21, 760)
        sw = draw.textbbox((0, 0), sublabel, font=f_sub)[2] + 56
        draw_pill(
            draw,
            (self.W - sw) // 2,
            776,
            (self.W + sw) // 2,
            832,
            fill=blend_rgb(self.c_card_alt, accent, 0.28),
            outline=accent,
            width=2,
        )
        draw_centered_text(draw, self.W // 2, 785, sublabel, f_sub, self.c_white)

        # Bold Hook Headline
        headline = hook.get("headline", episode["short_title"])
        f_head = self.fonts.get("bold", 66)
        lines = wrap_text(draw, headline, f_head, max_width=920)
        if len(lines) > 2:
            f_head = self.fonts.get("bold", 54)
            lines = wrap_text(draw, headline, f_head, max_width=920)
        hy = 884
        for line in lines[:3]:
            draw_centered_text(draw, self.W // 2, hy, line, f_head, self.c_white, shadow=(5, 8, 18))
            hy += int(f_head.size * 1.16)

        # Subtext
        subtext = hook.get("subtext", "")
        if subtext:
            f_st = self.fonts.get("reg", 33)
            for sline in wrap_text(draw, subtext, f_st, max_width=880)[:2]:
                if hy + 42 < 1180:
                    draw_centered_text(draw, self.W // 2, hy + 8, sline, f_st, self.c_muted)
                    hy += 44

        # Swipe CTA Pill at bottom
        swipe_txt = "DESLIZA PARA VER EL CÁLCULO →" if lang == "es" else "SWIPE FOR THE MATH →"
        draw_pill(draw, 118, 1198, self.W - 118, 1290, fill=self.c_emerald, outline=self.c_emerald_hi, width=3)
        f_sw = fit_single_line_font(draw, swipe_txt, self.fonts, "bold", 33, 24, 780)
        draw_centered_text(draw, self.W // 2, 1221, swipe_txt, f_sw, self.c_bg_deep)

        return self._save_jpeg(img, out_jpg)

    # -----------------------------------------------------------------------
    # Slide 2: Math & Regional Rates Breakdown
    # -----------------------------------------------------------------------
    def render_slide_02_math(self, episode: dict[str, Any], out_jpg: Path) -> Path:
        formula = self._find_scene(episode, "formula_breakdown", 1)
        accent_name = formula.get("accent", "amber")
        accent = self._accent_color(accent_name)
        lang = episode.get("lang", "en")

        img, draw = self._new_slide_canvas(episode, accent_name, slide_num=2, with_wash=True)

        # Eyebrow + Headline
        eye = sanitize_drawable_text(formula.get("eyebrow", "THE FORMULA").upper())
        f_eye = self.fonts.get("bold", 25)
        ew = draw.textbbox((0, 0), eye, font=f_eye)[2] + 54
        draw_pill(
            draw,
            (self.W - ew) // 2,
            134,
            (self.W + ew) // 2,
            184,
            fill=blend_rgb(self.c_bg_dark, accent, 0.25),
            outline=accent,
            width=2,
        )
        draw_centered_text(draw, self.W // 2, 143, eye, f_eye, accent)

        headline = formula.get("headline", "")
        f_head = self.fonts.get("bold", 58)
        lines = wrap_text(draw, headline, f_head, max_width=920)
        if len(lines) > 2:
            f_head = self.fonts.get("bold", 48)
            lines = wrap_text(draw, headline, f_head, max_width=920)
        hy = 200
        for line in lines[:2]:
            draw_centered_text(draw, self.W // 2, hy, line, f_head, self.c_white, shadow=(5, 8, 18))
            hy += int(f_head.size * 1.16)

        # Formula & Total Energy Card
        cy1 = max(hy + 18, 344)
        cy2 = cy1 + 292
        draw_card(draw, 56, cy1, self.W - 56, cy2, self.c_card, accent, radius=30, width=3, top_stripe=accent)

        pills = [sanitize_drawable_text(p) for p in formula.get("formula_pills", [])]
        f_pill = self.fonts.get("mono", 30)
        gap = 12
        widths = [draw.textbbox((0, 0), p, font=f_pill)[2] + (26 if len(p) <= 2 else 36) for p in pills]
        total_w = sum(widths) + gap * max(0, len(widths) - 1)
        if total_w > 900:
            f_pill = self.fonts.get("mono", 25)
            widths = [draw.textbbox((0, 0), p, font=f_pill)[2] + 24 for p in pills]
            total_w = sum(widths) + gap * max(0, len(widths) - 1)

        px = (self.W - total_w) // 2
        py = cy1 + 32
        for text, pw in zip(pills, widths):
            is_op = text in {"×", "+", "−", "=", "/"}
            if not is_op:
                draw.rounded_rectangle(
                    [px, py, px + pw, py + 66],
                    radius=16,
                    fill=self.c_bg_dark,
                    outline=accent,
                    width=2,
                )
            draw_centered_text(draw, px + pw // 2, py + 15, text, f_pill, accent if is_op else self.c_white)
            px += pw + gap

        # Highlighted Result Box inside Formula Card
        ry1, ry2 = py + 92, cy2 - 26
        draw.rounded_rectangle(
            [88, ry1, self.W - 88, ry2],
            radius=22,
            fill=blend_rgb(self.c_bg_deep, accent, 0.20),
            outline=accent,
            width=2,
        )
        f_rl = self.fonts.get("bold", 24)
        draw_centered_text(draw, self.W // 2, ry1 + 14, formula.get("result_label", "").upper(), f_rl, accent)
        res_val = formula.get("result_value", "")
        f_rv = fit_single_line_font(draw, res_val, self.fonts, "bold", 68, 42, 820)
        draw_centered_text(draw, self.W // 2, ry1 + 52, res_val, f_rv, self.c_white)

        # Regional Rates / Breakdown Rows
        sec_lbl = "DESGLOSE E IMPACTO REAL" if lang == "es" else "REGIONAL RATE & LOSS BREAKDOWN"
        f_sec = self.fonts.get("bold", 23)
        draw_centered_text(draw, self.W // 2, cy2 + 24, sec_lbl, f_sec, self.c_muted)

        rows = formula.get("rows", [])
        list_y = cy2 + 64
        row_h = 132
        row_gap = 18
        for i, row in enumerate(rows[:3]):
            y1 = list_y + i * (row_h + row_gap)
            y2 = y1 + row_h
            rc = self._accent_color(row.get("color", "emerald"))
            draw_card(
                draw,
                56,
                y1,
                self.W - 56,
                y2,
                self.c_card,
                blend_rgb(self.c_border, rc, 0.42),
                radius=24,
                width=2,
            )
            draw.rounded_rectangle([56, y1 + 20, 70, y2 - 20], radius=5, fill=rc)

            lbl_clean = sanitize_drawable_text(row["label"])
            val_clean = sanitize_drawable_text(row["value"])
            f_lbl = fit_single_line_font(draw, lbl_clean, self.fonts, "bold", 31, 22, 540)
            draw_safe_text(draw, (96, y1 + 44), lbl_clean, f_lbl, self.c_white)

            f_val = fit_single_line_font(draw, val_clean, self.fonts, "bold", 33, 23, 330)
            vw = draw.textbbox((0, 0), val_clean, font=f_val)[2]
            bx1 = self.W - 88 - vw - 36
            draw_pill(
                draw,
                bx1,
                y1 + 32,
                self.W - 84,
                y2 - 32,
                fill=blend_rgb(self.c_bg_deep, rc, 0.22),
                outline=rc,
                width=2,
            )
            draw_centered_text(draw, (bx1 + self.W - 84) // 2, y1 + 43, val_clean, f_val, rc)

        # Bottom Swipe Footer
        next_txt = "DESLIZA: COMPARATIVA VISUAL →" if lang == "es" else "SWIPE: HEAD-TO-HEAD COMPARISON →"
        draw_pill(draw, 136, 1204, self.W - 136, 1288, fill=(18, 30, 52), outline=self.c_emerald, width=3)
        f_nx = fit_single_line_font(draw, next_txt, self.fonts, "bold", 29, 22, 740)
        draw_centered_text(draw, self.W // 2, 1226, next_txt, f_nx, self.c_emerald_hi)

        return self._save_jpeg(img, out_jpg)

    # -----------------------------------------------------------------------
    # Slide 3: Visual Bar Comparison + Key Pro Tip
    # -----------------------------------------------------------------------
    def render_slide_03_comparison(self, episode: dict[str, Any], out_jpg: Path) -> Path:
        comp = self._find_scene(episode, "comparison_bars", 2)
        tips = self._find_scene(episode, "list_cards", 3)
        accent_name = comp.get("accent", "emerald")
        accent = self._accent_color(accent_name)
        lang = episode.get("lang", "en")

        img, draw = self._new_slide_canvas(episode, accent_name, slide_num=3, with_wash=True)

        # Eyebrow + Headline
        eye = sanitize_drawable_text(comp.get("eyebrow", "COMPARISON").upper())
        f_eye = self.fonts.get("bold", 24)
        ew = draw.textbbox((0, 0), eye, font=f_eye)[2] + 50
        draw_pill(
            draw,
            (self.W - ew) // 2,
            128,
            (self.W + ew) // 2,
            176,
            fill=blend_rgb(self.c_bg_dark, accent, 0.24),
            outline=accent,
            width=2,
        )
        draw_centered_text(draw, self.W // 2, 136, eye, f_eye, accent)

        headline = comp.get("headline", "")
        f_head = self.fonts.get("bold", 54)
        lines = wrap_text(draw, headline, f_head, max_width=920)
        hy = 188
        for line in lines[:2]:
            draw_centered_text(draw, self.W // 2, hy, line, f_head, self.c_white, shadow=(5, 8, 18))
            hy += int(f_head.size * 1.15)

        # Delta Badge Pill
        delta = sanitize_drawable_text(comp.get("delta_badge", ""))
        badge_y = max(hy + 10, 322)
        f_db = self.fonts.get("bold", 34)
        db_w = draw.textbbox((0, 0), delta, font=f_db)[2] + 68
        draw_pill(
            draw,
            (self.W - db_w) // 2,
            badge_y,
            (self.W + db_w) // 2,
            badge_y + 62,
            fill=self.c_emerald,
            outline=self.c_emerald_hi,
            width=3,
        )
        draw_centered_text(draw, self.W // 2, badge_y + 9, delta, f_db, self.c_bg_deep)

        # Visual Bar Chart Card
        bars = comp.get("bars", [])
        cy1 = badge_y + 80
        cy2 = 918
        draw_card(draw, 56, cy1, self.W - 56, cy2, self.c_card, self.c_border, radius=28, width=2)

        track_x1, track_x2 = 96, self.W - 96
        track_w = track_x2 - track_x1
        footer = comp.get("footer_note", "")
        chart_bottom = (cy2 - 74) if footer else (cy2 - 20)

        for frac in (0.25, 0.50, 0.75, 1.0):
            gx = track_x1 + int(track_w * frac)
            draw.line([(gx, cy1 + 22), (gx, chart_bottom - 10)], fill=(36, 50, 72), width=1)

        count = max(1, len(bars))
        slot_h = (chart_bottom - (cy1 + 22)) // count

        for i, bar in enumerate(bars):
            by = cy1 + 22 + i * slot_h
            bc = self._accent_color(bar.get("color", "emerald"))

            lbl_clean = sanitize_drawable_text(bar["label"])
            f_bl = fit_single_line_font(draw, lbl_clean, self.fonts, "bold", 32, 23, 560)
            draw_safe_text(draw, (track_x1, by), lbl_clean, f_bl, self.c_white)

            val_txt = sanitize_drawable_text(bar["display_value"])
            f_bv = fit_single_line_font(draw, val_txt, self.fonts, "bold", 35, 25, 300)
            vw = draw.textbbox((0, 0), val_txt, font=f_bv)[2]
            draw_safe_text(draw, (track_x2 - vw, by - 2), val_txt, f_bv, bc)

            sub_clean = sanitize_drawable_text(bar.get("sublabel", ""))
            f_sub = fit_single_line_font(draw, sub_clean, self.fonts, "reg", 22, 18, 840)
            draw_safe_text(draw, (track_x1, by + 39), sub_clean, f_sub, self.c_muted)

            bar_top = by + 72
            bar_h = 48 if count <= 2 else 38
            draw.rounded_rectangle(
                [track_x1, bar_top, track_x2, bar_top + bar_h],
                radius=bar_h // 2,
                fill=self.c_bg_dark,
                outline=(42, 56, 80),
                width=2,
            )

            ratio = clamp(float(bar["value"]) / max(float(bar["max_value"]), 0.01), 0.05, 1.0)
            fill_px = max(bar_h, int(track_w * ratio))
            draw.rounded_rectangle(
                [track_x1, bar_top, track_x1 + fill_px, bar_top + bar_h],
                radius=bar_h // 2,
                fill=bc,
            )
            draw.rounded_rectangle(
                [track_x1 + 10, bar_top + 5, max(track_x1 + 24, track_x1 + fill_px - 10), bar_top + 12],
                radius=3,
                fill=blend_rgb(bc, self.c_white, 0.35),
            )

            wtag = sanitize_drawable_text(bar.get("watts_tag", ""))
            if wtag:
                f_wt = self.fonts.get("bold", 21)
                wt_w = draw.textbbox((0, 0), wtag, font=f_wt)[2]
                if fill_px > wt_w + 34:
                    draw_safe_text(
                        draw,
                        (track_x1 + fill_px - wt_w - 16, bar_top + (bar_h - 26) // 2),
                        wtag,
                        f_wt,
                        self.c_bg_deep,
                    )
                else:
                    draw_safe_text(
                        draw,
                        (track_x1 + fill_px + 14, bar_top + (bar_h - 26) // 2),
                        wtag,
                        f_wt,
                        bc,
                    )

        if footer:
            draw.rounded_rectangle(
                [84, cy2 - 66, self.W - 84, cy2 - 14],
                radius=16,
                fill=blend_rgb(self.c_bg_deep, self.c_emerald, 0.16),
                outline=self.c_emerald,
                width=1,
            )
            f_ft = fit_single_line_font(draw, footer, self.fonts, "bold", 24, 18, 860)
            draw_centered_text(draw, self.W // 2, cy2 - 55, footer, f_ft, self.c_white)

        # Key Pro Tip / Takeaway Card below chart
        items = tips.get("items", [])
        top_item = items[0] if items else {"badge": "PRO", "title": "", "desc": "", "color": "emerald"}
        tip_accent = self._accent_color(tips.get("accent", "emerald"))
        ty1, ty2 = 940, 1176
        draw_card(
            draw,
            56,
            ty1,
            self.W - 56,
            ty2,
            fill=(16, 26, 45),
            outline=tip_accent,
            radius=28,
            width=3,
            top_stripe=tip_accent,
        )

        # Left Badge Box inside Pro Tip Card
        bx1, by1, bx2, by2 = 84, ty1 + 34, 232, ty2 - 34
        draw.rounded_rectangle(
            [bx1, by1, bx2, by2],
            radius=22,
            fill=blend_rgb(self.c_bg_deep, tip_accent, 0.25),
            outline=tip_accent,
            width=2,
        )
        draw_lightning_bolt(draw, (bx1 + bx2) // 2, by1 + 38, scale=1.0, fill=tip_accent)
        b_txt = sanitize_drawable_text(top_item.get("badge", "TIP"))
        f_bt = fit_single_line_font(draw, b_txt, self.fonts, "bold", 36, 22, 126)
        draw_centered_text(draw, (bx1 + bx2) // 2, by1 + 74, b_txt, f_bt, self.c_white)

        is_warning = tips.get("accent") == "red"
        tip_eyebrow = (
            ("VAMPIRO PRINCIPAL + IMPACTO" if is_warning else "TRUCO CLAVE DE AHORRO")
            if lang == "es"
            else ("TOP DRAIN + IMPACT" if is_warning else "KEY PRO TIP")
        )
        f_te = self.fonts.get("bold", 22)
        draw_safe_text(draw, (258, ty1 + 28), tip_eyebrow, f_te, tip_accent)

        t_title = sanitize_drawable_text(top_item.get("title", ""))
        f_tt = fit_single_line_font(draw, t_title, self.fonts, "bold", 34, 24, 720)
        draw_safe_text(draw, (258, ty1 + 64), t_title, f_tt, self.c_white)

        t_desc = sanitize_drawable_text(top_item.get("desc", ""))
        f_td = fit_single_line_font(draw, t_desc, self.fonts, "reg", 26, 20, 720)
        draw_safe_text(draw, (258, ty1 + 114), t_desc, f_td, self.c_muted)

        sum_val = sanitize_drawable_text(
            f"{tips.get('summary_label', '')}: {tips.get('summary_value', '')}".strip(": ")
        )
        if sum_val:
            f_sv = fit_single_line_font(draw, sum_val, self.fonts, "bold", 24, 18, 720)
            draw_safe_text(draw, (258, ty1 + 162), sum_val, f_sv, self.c_emerald_hi)

        # Bottom Swipe Footer
        next_txt = "DESLIZA: CALCULADORA GRATIS →" if lang == "es" else "SWIPE: FREE CALCULATOR →"
        draw_pill(draw, 150, 1204, self.W - 150, 1288, fill=(18, 30, 52), outline=self.c_emerald, width=3)
        f_nx = fit_single_line_font(draw, next_txt, self.fonts, "bold", 30, 22, 720)
        draw_centered_text(draw, self.W // 2, 1226, next_txt, f_nx, self.c_emerald_hi)

        return self._save_jpeg(img, out_jpg)

    # -----------------------------------------------------------------------
    # Slide 4: Smart Home Hero + Free Interactive Calculator CTA + Disclosure
    # -----------------------------------------------------------------------
    def render_slide_04_cta(self, episode: dict[str, Any], out_jpg: Path) -> Path:
        cta = self._find_scene(episode, "calculator_cta", 4)
        lang = episode.get("lang", "en")
        cta_url = self._resolve_cta_url(episode)

        img, draw = self._new_slide_canvas(episode, "emerald", slide_num=4)

        # Upper Hero: hero_smart_home.jpg
        tool_badge = "CALCULADORA INTERACTIVA GRATIS" if lang == "es" else "FREE INTERACTIVE CALCULATOR"
        self._composite_hero_photo(
            canvas=img,
            draw=draw,
            art_rel=self._resolve_hero_path(episode, is_cta=True),
            x1=56,
            y1=124,
            x2=self.W - 56,
            y2=544,
            radius=32,
            border_col=self.c_emerald,
            badge_text=tool_badge,
            zoom=1.03,
            focus_y=0.47,
        )

        # Interactive Calculator Callout Card docked below hero_smart_home.jpg
        cy1, cy2 = 492, 996
        draw_card(
            draw,
            60,
            cy1,
            self.W - 60,
            cy2,
            fill=(16, 26, 45),
            outline=self.c_emerald,
            radius=30,
            width=3,
            top_stripe=self.c_emerald,
        )

        # Clean Deep Calculator URL Bar
        clean_url = cta_url.replace("https://", "").replace("http://", "").rstrip("/")
        draw_pill(draw, 94, cy1 + 24, self.W - 94, cy1 + 72, fill=self.c_bg_deep, outline=self.c_border, width=2)
        f_url = fit_single_line_font(draw, clean_url, self.fonts, "mono", 22, 15, 840)
        draw_centered_text(draw, self.W // 2, cy1 + 34, clean_url, f_url, self.c_emerald_hi)

        # Bold CTA Headline
        headline = cta.get("headline", "")
        f_hd = self.fonts.get("bold", 50)
        h_lines = wrap_text(draw, headline, f_hd, max_width=880)
        hy = cy1 + 88
        for line in h_lines[:2]:
            draw_centered_text(draw, self.W // 2, hy, line, f_hd, self.c_white)
            hy += int(f_hd.size * 1.15)

        # 3 Compact Preview Input Rows
        iy = max(hy + 10, cy1 + 216)
        for inp in cta.get("calc_inputs", [])[:3]:
            draw.rounded_rectangle(
                [96, iy, self.W - 96, iy + 52],
                radius=14,
                fill=self.c_bg_dark,
                outline=self.c_border,
                width=1,
            )
            lbl = sanitize_drawable_text(inp["label"].upper())
            val = sanitize_drawable_text(inp["value"])
            f_l = fit_single_line_font(draw, lbl, self.fonts, "bold", 20, 15, 290)
            draw_safe_text(draw, (120, iy + 14), lbl, f_l, self.c_muted)

            f_v = fit_single_line_font(draw, val, self.fonts, "bold", 24, 18, 520)
            vw = draw.textbbox((0, 0), val, font=f_v)[2]
            draw_safe_text(draw, (self.W - 120 - vw, iy + 11), val, f_v, self.c_white)
            iy += 60

        # Highlighted Result Strip inside CTA Card
        ry1, ry2 = iy + 6, cy2 - 18
        draw.rounded_rectangle(
            [96, ry1, self.W - 96, ry2],
            radius=18,
            fill=blend_rgb(self.c_bg_deep, self.c_emerald, 0.24),
            outline=self.c_emerald_hi,
            width=2,
        )
        res_combo = f"{cta.get('calc_result_label', '').upper()}:  {cta.get('calc_result_value', '')}"
        f_rc = fit_single_line_font(draw, res_combo, self.fonts, "bold", 34, 22, 830)
        draw_centered_text(draw, self.W // 2, ry1 + (ry2 - ry1 - f_rc.size) // 2 - 3, res_combo, f_rc, self.c_white)

        # Big Bright Emerald Action Callout Pill
        btn_txt = (
            "USA LA CALCULADORA GRATIS — ENLACE EN EL POST"
            if lang == "es"
            else "OPEN FREE CALCULATOR — LINK IN POST CAPTION"
        )
        draw_pill(draw, 76, 1016, self.W - 76, 1104, fill=self.c_emerald, outline=self.c_emerald_hi, width=3)
        f_btn = fit_single_line_font(draw, btn_txt, self.fonts, "bold", 30, 21, 860)
        draw_centered_text(draw, self.W // 2, 1040, btn_txt, f_btn, self.c_bg_deep)

        # Mandatory Disclosure Footer Card
        disclosure = self.config["disclosures"][lang]
        draw.rounded_rectangle(
            [56, 1126, self.W - 56, 1312],
            radius=20,
            fill=(11, 18, 33),
            outline=(32, 48, 74),
            width=1,
        )
        f_disc = self.fonts.get("reg", 21)
        disc_lines = wrap_text(draw, disclosure, f_disc, max_width=910)
        dy = 1144
        for dline in disc_lines[:5]:
            draw_centered_text(draw, self.W // 2, dy, dline, f_disc, self.c_muted)
            dy += 30

        return self._save_jpeg(img, out_jpg)

    # -----------------------------------------------------------------------
    # Build Full 4-Slide Carousel + carousel_meta.json
    # -----------------------------------------------------------------------
    def build_carousel_caption(self, episode: dict[str, Any], cta_url: str) -> str:
        """Build high-CTR Facebook post caption (`texto`) with takeaways, deep URL & disclosure."""
        lang = episode.get("lang", "en")
        seo = episode["seo"]
        disclosure = self.config["disclosures"][lang]

        formula = self._find_scene(episode, "formula_breakdown", 1)
        comp = self._find_scene(episode, "comparison_bars", 2)
        tips = self._find_scene(episode, "list_cards", 3)

        bullets: list[str] = []
        res_lbl = formula.get("result_label", "").strip()
        res_val = formula.get("result_value", "").strip()
        if res_lbl and res_val:
            bullets.append(f"• {res_lbl.title()}: {res_val}")
        for row in formula.get("rows", [])[:2]:
            bullets.append(f"• {row['label']}: {row['value']}")
        if comp.get("footer_note"):
            bullets.append(f"• {comp['footer_note']}")
        elif tips.get("items"):
            t0 = tips["items"][0]
            bullets.append(f"• {t0['title']}: {t0['desc']}")

        bullet_block = "\n".join(bullets[:4])

        if lang == "es":
            cta_header = "Calcula tus números exactos en 10 segundos con nuestra herramienta gratuita:"
            swipe_line = "Desliza las 4 tarjetas para ver la fórmula completa y cómo ahorrar desde hoy."
        else:
            cta_header = "Run your exact numbers in 10 seconds with our free interactive calculator:"
            swipe_line = "Swipe through all 4 cards for the exact kWh breakdown and quickest fix."

        texto = (
            f"{episode['title']}\n\n"
            f"{seo['description_intro']}\n\n"
            f"{bullet_block}\n\n"
            f"{swipe_line}\n\n"
            f"{cta_header}\n"
            f"{cta_url}\n\n"
            f"{seo['hashtags']}\n\n"
            f"---\n"
            f"{disclosure}"
        )
        return texto[:8000]

    def build_episode_carousel(self, episode: dict[str, Any], episode_dir: Path) -> dict[str, Any]:
        """Generate all 4 1080x1350 .jpg slides and carousel_meta.json for an episode."""
        c_dir = episode_dir / "carousel"
        c_dir.mkdir(parents=True, exist_ok=True)

        s1 = self.render_slide_01_hook(episode, c_dir / "slide_01_hook.jpg")
        s2 = self.render_slide_02_math(episode, c_dir / "slide_02_math.jpg")
        s3 = self.render_slide_03_comparison(episode, c_dir / "slide_03_comparison.jpg")
        s4 = self.render_slide_04_cta(episode, c_dir / "slide_04_cta.jpg")

        slides = [str(s1), str(s2), str(s3), str(s4)]
        cta_url = self._resolve_cta_url(episode)
        texto = self.build_carousel_caption(episode, cta_url)

        meta = {
            "episode_id": episode["id"],
            "lang": episode["lang"],
            "title": episode["title"],
            "short_title": episode["short_title"],
            "cta_url": cta_url,
            "texto": texto,
            "hashtags": episode["seo"]["hashtags"],
            "disclosure": self.config["disclosures"][episode["lang"]],
            "dimensions": {
                "width": self.W,
                "height": self.H,
                "aspect_ratio": "4:5",
            },
            "slides": slides,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

        meta_path = c_dir / "carousel_meta.json"
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        return meta
