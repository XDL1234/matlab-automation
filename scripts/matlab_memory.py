#!/usr/bin/env python3
"""Read and append MATLAB automation project report memory."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path


def configure_stdio() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def report_path(project_root: Path) -> Path:
    return project_root.resolve() / ".codex-matlab" / "report.md"


def read_report(project_root: Path) -> int:
    path = report_path(project_root)
    if not path.exists():
        print(json.dumps({"exists": False, "path": str(path)}, ensure_ascii=False, indent=2))
        return 0
    print(path.read_text(encoding="utf-8", errors="replace"))
    return 0


def split_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def append_report(args: argparse.Namespace) -> int:
    root = Path(args.project_root)
    path = report_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)

    files = split_csv(args.files)
    commands = split_csv(args.commands)
    fixes = split_csv(args.fixes)
    issues = split_csv(args.remaining_issues)

    if not path.exists():
        path.write_text(
            "# Codex MATLAB 自动化报告记录\n\n"
            "此文件由 matlab-automation Skill 维护，用于跨 Codex 会话恢复项目工作状态。\n\n",
            encoding="utf-8",
        )

    def bullet(items: list[str]) -> str:
        if not items:
            return "- 无\n"
        return "".join(f"- {item}\n" for item in items)

    entry = [
        f"## {datetime.now().isoformat(timespec='seconds')}\n\n",
        f"**用户目标：** {args.goal or '未记录'}\n\n",
        f"**完成摘要：** {args.summary or '未记录'}\n\n",
        f"**MATLAB 路径：** `{args.matlab_exe or '未记录'}`\n\n",
        f"**运行结果：** {args.result or '未记录'}\n\n",
        "**涉及文件：**\n",
        bullet(files),
        "\n**执行命令：**\n",
        bullet(commands),
        "\n**修复摘要：**\n",
        bullet(fixes),
        "\n**剩余问题：**\n",
        bullet(issues),
        "\n",
    ]
    with path.open("a", encoding="utf-8") as handle:
        handle.write("".join(entry))

    print(json.dumps({"path": str(path), "updated": True}, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    configure_stdio()
    parser = argparse.ArgumentParser(description="Read or append MATLAB automation report memory.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    read_parser = subparsers.add_parser("read")
    read_parser.add_argument("--project-root", required=True)

    append_parser = subparsers.add_parser("append")
    append_parser.add_argument("--project-root", required=True)
    append_parser.add_argument("--goal")
    append_parser.add_argument("--summary")
    append_parser.add_argument("--matlab-exe")
    append_parser.add_argument("--result")
    append_parser.add_argument("--files", help="Comma-separated file list")
    append_parser.add_argument("--commands", help="Comma-separated command list")
    append_parser.add_argument("--fixes", help="Comma-separated fix list")
    append_parser.add_argument("--remaining-issues", help="Comma-separated remaining issue list")

    args = parser.parse_args()
    if args.command == "read":
        return read_report(Path(args.project_root))
    return append_report(args)


if __name__ == "__main__":
    sys.exit(main())
