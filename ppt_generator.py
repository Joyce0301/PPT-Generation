from __future__ import annotations

from pathlib import Path
from typing import Iterable

from pptx import Presentation  # type: ignore

from slide_planner import SlideSpec


def generate_ppt(
    slides: Iterable[SlideSpec],
    output_path: str | Path,
    *,
    title: str | None = None,
    subtitle: str | None = None,
) -> Path:
    """
    Generate a PPTX file from a list of SlideSpec.

    - Optionally adds a title slide at the beginning.
    - Subsequent slides use the "Title and Content" layout.
    """
    prs = Presentation()

    if title or subtitle:
        _add_title_slide(prs, title or "", subtitle or "")

    for spec in slides:
        _add_content_slide(prs, spec)

    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output))
    return output


def _add_title_slide(prs: Presentation, title: str, subtitle: str) -> None:
    layout = prs.slide_layouts[0]  # Title Slide
    slide = prs.slides.add_slide(layout)
    title_placeholder = slide.shapes.title
    subtitle_placeholder = slide.placeholders[1] if len(slide.placeholders) > 1 else None

    if title_placeholder is not None:
        title_placeholder.text = title
    if subtitle_placeholder is not None:
        subtitle_placeholder.text = subtitle


def _add_content_slide(prs: Presentation, spec: SlideSpec) -> None:
    layout = prs.slide_layouts[1]  # Title and Content
    slide = prs.slides.add_slide(layout)

    title_placeholder = slide.shapes.title
    if title_placeholder is not None:
        title_placeholder.text = spec.title

    if len(slide.placeholders) < 2:
        return

    content_placeholder = slide.placeholders[1]
    text_frame = content_placeholder.text_frame

    first = True
    for bullet in spec.bullets:
        if first:
            text_frame.text = bullet
            first = False
        else:
            p = text_frame.add_paragraph()
            p.text = bullet
            p.level = 0

