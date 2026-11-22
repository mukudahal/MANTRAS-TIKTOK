"""Deterministic full-color motion engine for each approved spoken mantra phrase.

Source images MUST be separate original scenes, not upscaled grayscale stills.
No ffmpeg zoompan; OpenCV float warpAffine + animated light, dust and captions.
"""
from __future__ import annotations

import math
import random
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import regex
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

PALETTE = {
    "teal_shadow": (48, 36, 8),  # OpenCV BGR
    "saffron": (78, 174, 245),
    "gold_hex": "#FFE1A2",
    "white_hex": "#FFF6E8",
}
MAX_CAPTION_WIDTH = 840


def assert_devanagari_font(font_path: Path, strings: list[str]) -> None:
    if not features.check("raqm"):
        raise RuntimeError("Pillow must have libraqm to shape Devanagari conjuncts")
    with TTFont(str(font_path)) as font:
        cmap = set()
        for table in font["cmap"].tables:
            if table.isUnicode():
                cmap.update(table.cmap)
    missing = {
        char for text in strings for char in text
        if not char.isspace() and ord(char) not in cmap
    }
    if missing:
        raise ValueError(f"Font is missing glyphs (tofu risk): {sorted(missing)}")


def grapheme_typewriter(text: str, elapsed: float, duration: float) -> str:
    """Reveal whole Unicode grapheme clusters, never half a conjunct/matra."""
    if duration <= 0:
        raise ValueError("Line duration must be positive")
    graphemes = regex.findall(r"\X", text)
    proportion = max(0., min(1., elapsed / duration))
    count = min(len(graphemes), math.floor(len(graphemes) * proportion + 1e-9))
    return "".join(graphemes[:count])


def smoothstep(value: float) -> float:
    x = max(0., min(1., value))
    return x * x * (3 - 2 * x)


def scene_at(time_seconds: float, cues: list[dict[str, Any]]) -> int:
    """Scene index changes at actual, reviewed audio-cue boundaries."""
    for n in range(len(cues) - 1, -1, -1):
        if time_seconds >= cues[n]["start_seconds"]:
            return n
    return 0


def check_real_color_image(path: Path, width=1080, height=1920) -> np.ndarray:
    image = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if image is None:
        raise FileNotFoundError(f"Missing scene image: {path}")
    h, w = image.shape[:2]
    if w < round(width * 1.3) or h < round(height * 1.3):
        raise ValueError(f"Image {path} must be at least 1.3x canvas resolution")
    hsv = cv2.cvtColor(cv2.resize(image, (256, 456)), cv2.COLOR_BGR2HSV)
    saturation = float(np.mean(hsv[:, :, 1]))
    if saturation < 24:
        raise ValueError(f"Scene is too close to grayscale: {path}, saturation {saturation:.1f}")
    return image


def prepare_background(image: np.ndarray, width=1080, height=1920) -> np.ndarray:
    """Crop the original color source without distortion, preserving 30% overscan."""
    w, h = round(width * 1.32), round(height * 1.32)
    src_h, src_w = image.shape[:2]
    aspect = w / h
    if src_w / src_h > aspect:
        crop_w = round(src_h * aspect)
        left = (src_w - crop_w) // 2
        image = image[:, left:left + crop_w]
    else:
        crop_h = round(src_w / aspect)
        top = (src_h - crop_h) // 2
        image = image[top:top + crop_h]
    return cv2.resize(image, (w, h), interpolation=cv2.INTER_AREA)


def ken_burns(bg: np.ndarray, elapsed: float, duration: float, width=1080, height=1920) -> np.ndarray:
    """Float-pixel transform, eased 1.00→1.12 and 2% pan. No integer jitter."""
    progress = smoothstep(elapsed / max(0.001, duration))
    zoom = 1.0 + 0.12 * progress
    center_x = (bg.shape[1] / 2) + width * .02 * (2 * progress - 1)
    center_y = (bg.shape[0] / 2) + height * .018 * math.sin(math.pi * progress)
    matrix = np.array([
        [zoom, 0., width / 2 - zoom * center_x],
        [0., zoom, height / 2 - zoom * center_y],
    ], dtype=np.float32)
    return cv2.warpAffine(bg, matrix, (width, height), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REFLECT_101)


@lru_cache(maxsize=12)
def motes(scene_index: int, count: int = 82) -> tuple[tuple[float, float, float, float, float], ...]:
    rng = random.Random(71059 + scene_index)
    return tuple(
        (rng.random(), rng.random(), .012 + rng.random() * .038,
         rng.random() * math.tau, 1 + rng.random() * 2)
        for _ in range(count)
    )


def atmospheric_light(frame: np.ndarray, second: float, scene_index: int) -> np.ndarray:
    """Animated moon shafts, diyas, embers and a delicate living warm halo."""
    h, w = frame.shape[:2]
    sw, sh = max(2, w // 4), max(2, h // 4)
    haze = np.zeros((sh, sw, 3), np.uint8)
    # Animated volumetric rays start at upper-left moon/window.
    drift = .027 * math.sin(second * .16)
    for i in range(4):
        peak_x = int((.16 + i * .10 + drift) * sw)
        cv2.line(haze, (int(sw * .10), 0),
                 (peak_x + int(i * sw * .07), sh),
                 (102, 186, 222), max(3, int(sw * (.06 + .014 * i))))
    haze = cv2.GaussianBlur(haze, (0, 0), sigmaX=18)
    particles = np.zeros_like(haze)
    for x, y, speed, phase, radius in motes(scene_index):
        xx = int((x + .018 * math.sin(second * .48 + phase)) * sw) % sw
        yy = int(((y - second * speed) % 1.) * sh)
        flicker = .62 + .38 * math.sin(second * 1.5 + phase) ** 2
        c = (int(49 * flicker), int(163 * flicker), int(255 * flicker))
        cv2.circle(particles, (xx, yy), max(1, round(radius)), c, -1, cv2.LINE_AA)
    particles = cv2.GaussianBlur(particles, (0, 0), 1.1)
    haze = cv2.addWeighted(haze, 0.65, particles, 0.85, 0)
    full = cv2.resize(haze, (w, h), interpolation=cv2.INTER_LINEAR)
    return cv2.addWeighted(frame, .97, full, .16, 0)


def shadow_scrim(frame: np.ndarray) -> np.ndarray:
    """Transparent-to-dark lower gradient, never an opaque UI/card."""
    h, w = frame.shape[:2]
    bottom_start = round(h * .50)
    gradient = np.linspace(0.0, 0.66, h - bottom_start, dtype=np.float32)[:, None, None]
    output = frame.copy()
    output[bottom_start:, :, :] = (
        frame[bottom_start:, :, :].astype(np.float32) * (1 - gradient)
    ).astype(np.uint8)
    return output


def _fit_lines(draw: ImageDraw.ImageDraw, text: str, font_path: Path, width: int, base_size: int):
    for size in range(base_size, 31, -2):
        font = ImageFont.truetype(str(font_path), size, layout_engine=ImageFont.Layout.RAQM)
        words = text.split()
        lines, current = [], ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if current and draw.textlength(candidate, font=font) > width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        if len(lines) <= 2 and all(draw.textlength(line, font=font) <= width for line in lines):
            return font, lines
    raise ValueError("Caption too long for two-line safe area")


def draw_typewriter(
    frame: np.ndarray, text: str, elapsed: float, duration: float,
    font_path: Path, *, is_sanskrit: bool, show_title: str = "", reference: str = ""
) -> np.ndarray:
    """Lower-third captions with complete RAQM-shaped clusters and soft shadow."""
    h, w = frame.shape[:2]
    canvas = Image.fromarray(cv2.cvtColor(shadow_scrim(frame), cv2.COLOR_BGR2RGB)).convert("RGBA")
    layer = Image.new("RGBA", (w, h))
    draw = ImageDraw.Draw(layer)
    if show_title:
        small = ImageFont.truetype(str(font_path), 37, layout_engine=ImageFont.Layout.RAQM)
        draw.text((w / 2, round(h * .16)), show_title, font=small, anchor="mm",
                  fill="#FFE1A2")
        draw.text((w / 2, round(h * .195)), reference, font=small, anchor="mm",
                  fill="#F4E9D2")
    visible = grapheme_typewriter(text, elapsed, duration)
    if visible:
        font, lines = _fit_lines(draw, visible, font_path, max(120, w - 2 * 120),
                                 73 if is_sanskrit else 48)
        baseline = h - 490
        line_height = int(font.size * 1.48)
        total_height = len(lines) * line_height
        for line_idx, line in enumerate(lines):
            pos = (w / 2, baseline - total_height / 2 + line_idx * line_height)
            draw.text(pos, line, font=font, anchor="mm",
                      fill="#FFE4A6" if is_sanskrit else "#FFF4E8")
    glow = layer.filter(ImageFilter.GaussianBlur(radius=7))
    glow.putalpha(glow.getchannel("A").point(lambda x: min(110, round(x * .35))))
    result = Image.alpha_composite(canvas, glow)
    result = Image.alpha_composite(result, layer)
    return cv2.cvtColor(np.array(result.convert("RGB")), cv2.COLOR_RGB2BGR)


def draw_frame(
    backgrounds: list[np.ndarray], captions: list[dict[str, Any]],
    second: float, font_path: Path, title: str, reference: str,
    width=1080, height=1920, dissolve_seconds=1.5
) -> tuple[np.ndarray, int]:
    if not captions or len(backgrounds) != len(captions):
        raise ValueError("Every vocal phrase requires exactly one matching original scene")
    idx = scene_at(second, captions)
    cue = captions[idx]
    start, end = cue["start_seconds"], cue["end_seconds"]
    f = ken_burns(backgrounds[idx], second - start, end - start, width, height)
    if idx > 0 and start <= second < start + dissolve_seconds:
        prior = captions[idx - 1]
        previous = ken_burns(backgrounds[idx - 1], second - prior["start_seconds"],
                             prior["end_seconds"] - prior["start_seconds"], width, height)
        alpha = smoothstep((second - start) / dissolve_seconds)
        f = cv2.addWeighted(previous, 1-alpha, f, alpha, 0)
    f = atmospheric_light(f, second, idx)
    # Reveal the whole mantra before the phrase finishes, then hold the
    # completed lettering on screen. Never leave the last matra invisible.
    reveal_duration = max(0.25, (end - start) * 0.72)
    f = draw_typewriter(f, cue["text"], second - start, reveal_duration,
                        font_path, is_sanskrit=cue.get("kind") == "sanskrit",
                        show_title=title, reference=reference)
    return f, idx
