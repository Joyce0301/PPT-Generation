from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, List


@dataclass
class SlideSpec:
    title: str
    bullets: List[str]


def plan_slides(
    text: str,
    *,
    strategy: str = "auto",
    max_bullets: int = 5,
    max_chars_per_bullet: int = 120,
) -> List[SlideSpec]:
    """
    Convert raw text into a list of SlideSpec.

    - strategy="auto": use Markdown-like headings as slide titles.
    - strategy="by-paragraph": split by paragraphs, then pack into slides.
    """
    strategy = strategy.lower()
    if strategy not in {"auto", "by-paragraph"}:
        raise ValueError(f"Unknown strategy: {strategy}")

    if max_bullets <= 0:
        raise ValueError("max_bullets must be > 0")
    if max_chars_per_bullet <= 0:
        raise ValueError("max_chars_per_bullet must be > 0")

    normalized = _normalize_text(text)

    if strategy == "by-paragraph":
        paragraphs = _split_into_paragraphs(normalized)
        bullets = list(_paragraphs_to_bullets(paragraphs, max_chars_per_bullet))
        return _pack_bullets_into_slides(
            bullets,
            default_title="内容",
            max_bullets=max_bullets,
        )

    # auto: try to detect headings, then use them as slide titles
    lines = normalized.splitlines()
    slides: List[SlideSpec] = []

    current_title: str | None = None
    current_bullets: List[str] = []

    def flush_current() -> None:
        nonlocal current_title, current_bullets
        if current_title or current_bullets:
            title = current_title or "内容"
            slides.append(SlideSpec(title=title, bullets=current_bullets))
        current_title = None
        current_bullets = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        if _is_heading(stripped):
            # finish previous slide
            flush_current()
            current_title = _strip_heading_markers(stripped)
            continue

        for bullet in _line_to_bullets(stripped, max_chars_per_bullet):
            current_bullets.append(bullet)
            if len(current_bullets) >= max_bullets:
                flush_current()

    # flush leftovers
    flush_current()

    return slides


def _normalize_text(text: str) -> str:
    # Normalize line endings and strip leading/trailing whitespace
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def _split_into_paragraphs(text: str) -> List[str]:
    parts = re.split(r"\n\s*\n+", text)
    return [p.strip() for p in parts if p.strip()]


def _paragraphs_to_bullets(
    paragraphs: Iterable[str],
    max_chars_per_bullet: int,
) -> Iterable[str]:
    for para in paragraphs:
        for bullet in _line_to_bullets(para, max_chars_per_bullet):
            yield bullet


def _is_heading(line: str) -> bool:
    # Markdown-style headings: #, ##, ### ...
    if re.match(r"^#{1,6}\s+\S", line):
        return True
    return False


def _strip_heading_markers(line: str) -> str:
    # Remove leading # markers and surrounding spaces
    return re.sub(r"^#{1,6}\s*", "", line).strip()


def _line_to_bullets(line: str, max_chars_per_bullet: int) -> List[str]:
    """
    Convert a single line of text into one or more bullet items.
    - Remove list markers like -, *, 1. 2)
    - Split long text into multiple bullets by punctuation or spaces.
    """
    # Remove common list markers
    line = re.sub(r"^[-*+]\s+", "", line)
    line = re.sub(r"^\d+[\.\)]\s+", "", line)
    line = line.strip()
    if not line:
        return []

    if len(line) <= max_chars_per_bullet:
        return [line]

    # Prefer splitting by Chinese punctuation or periods / semicolons
    segments = re.split(r"(?<=[。！？；;.!?])\s*", line)
    bullets: List[str] = []
    buffer = ""

    for seg in segments:
        seg = seg.strip()
        if not seg:
            continue
        candidate = (buffer + " " + seg).strip() if buffer else seg
        if len(candidate) <= max_chars_per_bullet:
            buffer = candidate
        else:
            if buffer:
                bullets.append(buffer)
            if len(seg) <= max_chars_per_bullet:
                buffer = seg
            else:
                # Hard split very long segment by spaces as a fallback
                for chunk in _hard_split(seg, max_chars_per_bullet):
                    bullets.append(chunk)
                buffer = ""

    if buffer:
        bullets.append(buffer)

    return bullets


def _hard_split(text: str, max_len: int) -> Iterable[str]:
    words = text.split()
    if not words:
        # No spaces, just cut by fixed length
        for i in range(0, len(text), max_len):
            yield text[i : i + max_len]
        return

    buf = ""
    for w in words:
        candidate = (buf + " " + w).strip() if buf else w
        if len(candidate) <= max_len:
            buf = candidate
        else:
            if buf:
                yield buf
            if len(w) <= max_len:
                buf = w
            else:
                # Single word too long, brute-force split
                for i in range(0, len(w), max_len):
                    yield w[i : i + max_len]
                buf = ""
    if buf:
        yield buf

