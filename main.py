from __future__ import annotations

import argparse
import sys
from pathlib import Path

from document_reader import read_document, UnsupportedFileTypeError
from ppt_generator import generate_ppt
from slide_planner import plan_slides
from ai_outline import AIOutlineConfig, AIOutlineError, build_outline_with_ai


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="根据文档内容自动生成 PPT（支持 txt / md / docx / pdf）。",
    )
    parser.add_argument(
        "input_path",
        help="输入文档路径（txt / md / docx / pdf）",
    )
    parser.add_argument(
        "--output",
        "-o",
        default="output.pptx",
        help="输出 PPT 文件路径（默认：output.pptx）",
    )
    parser.add_argument(
        "--title",
        help="PPT 标题页标题（可选）",
    )
    parser.add_argument(
        "--subtitle",
        help="PPT 标题页副标题（可选）",
    )
    parser.add_argument(
        "--strategy",
        choices=["auto", "by-paragraph"],
        default="auto",
        help="内容拆分策略：auto=按标题自动拆分；by-paragraph=按段落拆分（默认：auto）",
    )
    parser.add_argument(
        "--use-ai-outline",
        action="store_true",
        help="是否先使用大模型根据文档生成内容结构大纲，再按大纲生成 PPT。",
    )
    parser.add_argument(
        "--outline-prompt",
        help="告诉 AI 你期望的内容结构和侧重点（例如：适合领导汇报、突出业务价值、控制在 15 页内等）。",
    )
    parser.add_argument(
        "--ai-model",
        default="gpt-4o-mini",
        help="用于生成大纲的模型名称（默认：gpt-4o-mini，可根据你的账号情况调整）。",
    )
    parser.add_argument(
        "--max-bullets",
        type=int,
        default=5,
        help="每页最多的项目符号条目数（默认：5）",
    )
    parser.add_argument(
        "--max-chars-per-bullet",
        type=int,
        default=120,
        help="每条项目符号允许的最大字符数，超出将自动拆分（默认：120）",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    input_path = Path(args.input_path)
    if not input_path.is_file():
        print(f"输入文件不存在：{input_path}", file=sys.stderr)
        return 1

    try:
        raw_text = read_document(input_path)
    except UnsupportedFileTypeError as e:
        print(str(e), file=sys.stderr)
        return 1
    except Exception as e:  # pragma: no cover - generic safeguard
        print(f"读取文档时出错：{e}", file=sys.stderr)
        return 1

    # 先根据配置决定是直接本地规划，还是通过 AI 生成大纲
    if args.use_ai_outline:
        try:
            outline_config = AIOutlineConfig(
                model=args.ai_model,
                outline_prompt=args.outline_prompt,
                max_bullets=args.max_bullets,
                max_chars_per_bullet=args.max_chars_per_bullet,
            )
            slides = build_outline_with_ai(raw_text, outline_config)
        except AIOutlineError as e:
            print(str(e), file=sys.stderr)
            return 1
        except Exception as e:  # pragma: no cover - generic safeguard
            print(f"使用 AI 生成内容结构大纲时出错：{e}", file=sys.stderr)
            return 1
    else:
        try:
            slides = plan_slides(
                raw_text,
                strategy=args.strategy,
                max_bullets=args.max_bullets,
                max_chars_per_bullet=args.max_chars_per_bullet,
            )
        except Exception as e:  # pragma: no cover - generic safeguard
            print(f"生成幻灯片结构时出错：{e}", file=sys.stderr)
            return 1

    if not slides:
        print(\"未从文档中提取到有效内容，无法生成 PPT。\", file=sys.stderr)
        return 1

    output_path = args.output
    try:
        result_path = generate_ppt(
            slides,
            output_path=output_path,
            title=args.title,
            subtitle=args.subtitle,
        )
    except Exception as e:  # pragma: no cover - generic safeguard
        print(f\"生成 PPT 时出错：{e}\", file=sys.stderr)
        return 1

    print(f\"PPT 已生成：{result_path}\")
    return 0


if __name__ == \"__main__\":  # pragma: no cover
    raise SystemExit(main())

