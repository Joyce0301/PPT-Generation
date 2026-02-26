from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import List, TypedDict

from openai import OpenAI  # type: ignore

from slide_planner import SlideSpec


class OutlineSlide(TypedDict):
    title: str
    bullets: List[str]


class OutlineResponse(TypedDict):
    slides: List[OutlineSlide]


@dataclass
class AIOutlineConfig:
    model: str = "gpt-4o-mini"
    outline_prompt: str | None = None
    max_bullets: int = 5
    max_chars_per_bullet: int = 120


class AIOutlineError(RuntimeError):
    pass


def _get_client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise AIOutlineError(
            "未找到 OPENAI_API_KEY 环境变量，请先配置后再使用 --use-ai-outline 功能。"
        )
    return OpenAI(api_key=api_key)


def build_outline_with_ai(
    raw_text: str,
    config: AIOutlineConfig,
) -> List[SlideSpec]:
    """
    使用大模型基于原始文档和用户说明生成大纲，并转换为 SlideSpec 列表。
    """
    client = _get_client()

    user_prompt = config.outline_prompt or (
        "请根据下面的文档内容，生成一个适合制作演示文稿（PPT）的内容结构大纲，"
        "突出逻辑层次和关键要点。"
    )

    system_instructions = (
        "你是一个擅长将长文档整理成演示文稿大纲的助手。"
        "请根据用户的说明和文档内容，输出 JSON 格式的大纲，"
        "用于直接生成 PPT，每一页包含标题和若干要点。"
        f"每页建议不超过 {config.max_bullets} 条要点，"
        f"每条要点长度尽量控制在 {config.max_chars_per_bullet} 字以内。"
        "如果原文结构混乱，请主动进行合理的重组。"
    )

    json_schema_description = (
        "只输出一个 JSON，对象结构为：\n"
        '{\n'
        '  "slides": [\n'
        '    {\n'
        '      "title": "页面标题",\n'
        '      "bullets": ["要点1", "要点2", "..."]\n'
        "    }\n"
        "  ]\n"
        "}\n"
        "不要输出任何额外说明、注释或 Markdown，只能是 JSON。"
    )

    messages = [
        {
            "role": "system",
            "content": system_instructions,
        },
        {
            "role": "user",
            "content": (
                f"用户的结构要求：{user_prompt}\n\n"
                "下面是文档全文：\n\n"
                f"{raw_text}\n\n"
                f"{json_schema_description}"
            ),
        },
    ]

    try:
        completion = client.responses.create(
            model=config.model,
            input=messages,
            response_format={"type": "json_object"},
        )
    except Exception as exc:  # pragma: no cover - 网络/环境相关异常
        raise AIOutlineError(f"调用大模型接口失败：{exc}") from exc

    try:
        content = completion.output[0].content[0].text  # type: ignore[assignment]
    except Exception as exc:  # pragma: no cover - SDK 结构变化兜底
        raise AIOutlineError(f"解析大模型返回结果失败：{exc}") from exc

    try:
        data: OutlineResponse = json.loads(content)
    except json.JSONDecodeError as exc:
        raise AIOutlineError(f"大模型未返回合法 JSON：{exc}") from exc

    if "slides" not in data or not isinstance(data["slides"], list):
        raise AIOutlineError("大纲 JSON 中缺少 slides 字段，或格式不正确。")

    slide_specs: List[SlideSpec] = []
    for idx, slide in enumerate(data["slides"], start=1):
        title = (slide.get("title") or f"第 {idx} 页").strip()
        raw_bullets = slide.get("bullets") or []
        bullets: List[str] = []
        for b in raw_bullets:
            if not isinstance(b, str):
                continue
            text = b.strip()
            if not text:
                continue
            bullets.append(text)

        if not bullets:
            # 至少保证一条空要点，以免生成空内容页
            bullets = ["（本页内容由 AI 预留，请根据需要补充）"]

        slide_specs.append(SlideSpec(title=title, bullets=bullets))

    return slide_specs

