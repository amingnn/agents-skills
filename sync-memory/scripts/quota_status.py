#!/usr/bin/env python3
"""Print a compact Codex quota/status footer from local rollout events."""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


def codex_home(value: str | None = None) -> Path:
    if value:
        return Path(value).expanduser().resolve()
    return Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")).expanduser().resolve()


def config_path(home: Path) -> Path:
    return home / "shared-memory" / "quota-footer.json"


def read_enabled(home: Path) -> bool:
    path = config_path(home)
    if not path.exists():
        return True
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return True
    return bool(data.get("enabled", True))


def write_enabled(home: Path, enabled: bool) -> None:
    path = config_path(home)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"enabled": enabled}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def find_latest_rollout(home: Path, cwd: str | None = None) -> Path | None:
    state_db = home / "state_5.sqlite"
    if state_db.exists():
        try:
            with sqlite3.connect(state_db) as conn:
                conn.row_factory = sqlite3.Row
                if cwd:
                    row = conn.execute(
                        """
                        SELECT rollout_path
                        FROM threads
                        WHERE cwd = ? AND rollout_path != ''
                        ORDER BY updated_at_ms DESC, updated_at DESC
                        LIMIT 1
                        """,
                        (str(Path(cwd).expanduser().resolve()),),
                    ).fetchone()
                    if row and row["rollout_path"]:
                        path = Path(row["rollout_path"]).expanduser()
                        if path.exists():
                            return path

                row = conn.execute(
                    """
                    SELECT rollout_path
                    FROM threads
                    WHERE rollout_path != ''
                    ORDER BY updated_at_ms DESC, updated_at DESC
                    LIMIT 1
                    """
                ).fetchone()
                if row and row["rollout_path"]:
                    path = Path(row["rollout_path"]).expanduser()
                    if path.exists():
                        return path
        except sqlite3.Error:
            pass

    candidates = list((home / "sessions").glob("**/rollout-*.jsonl"))
    candidates.extend((home / "archived_sessions").glob("rollout-*.jsonl"))
    if not candidates:
        return None
    return max(candidates, key=lambda path: path.stat().st_mtime)


def latest_token_count(path: Path) -> dict[str, Any] | None:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None

    for line in reversed(lines):
        if '"type":"token_count"' not in line and '"type": "token_count"' not in line:
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        payload = event.get("payload")
        if isinstance(payload, dict) and payload.get("type") == "token_count":
            return payload
    return None


def compact_number(value: int | float | None) -> str:
    if value is None:
        return "?"
    number = float(value)
    if number >= 1_000_000:
        text = f"{number / 1_000_000:.1f}M"
    elif number >= 1_000:
        text = f"{number / 1_000:.1f}K"
    else:
        text = str(int(number))
    return text.replace(".0", "")


def integer_number(value: int | float | None) -> str:
    if value is None:
        return "?"
    return f"{int(value):,}"


def percent_remaining(used_percent: float | None) -> int | None:
    if used_percent is None:
        return None
    return max(0, min(100, round(100 - used_percent)))


def progress_bar(remaining_percent: int | None, width: int = 32) -> str:
    if remaining_percent is None:
        return "?" * width
    remaining = max(0, min(width, round(width * remaining_percent / 100)))
    return "█" * remaining + "░" * (width - remaining)


def local_reset_label(epoch_seconds: int | float | None) -> str:
    if not epoch_seconds:
        return "未知"
    reset = datetime.fromtimestamp(float(epoch_seconds)).astimezone()
    now = datetime.now().astimezone()
    if reset.date() == now.date() or (reset - now).total_seconds() < 36 * 60 * 60:
        return reset.strftime("%H:%M")
    return f"{reset.month}月{reset.day}日"


def context_usage(info: dict[str, Any]) -> tuple[int | None, int | None]:
    window = info.get("model_context_window")
    last_usage = info.get("last_token_usage") if isinstance(info.get("last_token_usage"), dict) else {}
    last_tokens = last_usage.get("total_tokens")

    # Codex's UI context meter matches the most recent request footprint, not
    # cumulative thread usage.
    used = last_tokens
    return (int(used) if isinstance(used, int) else None, int(window) if isinstance(window, int) else None)


def format_quota(payload: dict[str, Any]) -> str:
    info = payload.get("info") if isinstance(payload.get("info"), dict) else {}
    rate_limits = payload.get("rate_limits") if isinstance(payload.get("rate_limits"), dict) else {}

    used, window = context_usage(info)
    context_remaining = None
    if used is not None and window:
        context_remaining = max(0, min(100, round(100 - used * 100 / window)))

    primary = rate_limits.get("primary") if isinstance(rate_limits.get("primary"), dict) else {}
    secondary = rate_limits.get("secondary") if isinstance(rate_limits.get("secondary"), dict) else {}
    primary_remaining = percent_remaining(float(primary["used_percent"])) if "used_percent" in primary else None
    secondary_remaining = percent_remaining(float(secondary["used_percent"])) if "used_percent" in secondary else None

    context_line = (
        f"背景信息:      剩余 {context_remaining if context_remaining is not None else '?'}%  "
        f"(已使用 {integer_number(used)}/共 {compact_number(window)})"
    )
    primary_line = (
        f"5 小时限额:   {progress_bar(primary_remaining)}  "
        f"剩余 {primary_remaining if primary_remaining is not None else '?'}%  "
        f"(重置时间: {local_reset_label(primary.get('resets_at'))})"
    )
    secondary_line = (
        f"7 天限额:     {progress_bar(secondary_remaining)}  "
        f"剩余 {secondary_remaining if secondary_remaining is not None else '?'}%  "
        f"(重置时间: {local_reset_label(secondary.get('resets_at'))})"
    )
    return "\n".join([context_line, primary_line, secondary_line])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Print a Codex quota footer from local token_count events.")
    parser.add_argument(
        "action",
        nargs="?",
        choices=["on", "off", "status"],
        help="Enable, disable, or inspect the quota footer switch.",
    )
    parser.add_argument("--codex-home", help="Override Codex home. Defaults to CODEX_HOME or ~/.codex.")
    parser.add_argument("--cwd", help="Prefer the newest thread for this workspace.")
    parser.add_argument("--rollout", help="Read a specific rollout JSONL file.")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    home = codex_home(args.codex_home)

    if args.action == "on":
        write_enabled(home, True)
        print("额度页脚: 开启")
        return 0
    if args.action == "off":
        write_enabled(home, False)
        print("额度页脚: 关闭")
        return 0
    if args.action == "status":
        print(f"额度页脚: {'开启' if read_enabled(home) else '关闭'}")
        print(f"配置文件: {config_path(home)}")
        return 0

    if not read_enabled(home):
        return 0

    rollout = Path(args.rollout).expanduser().resolve() if args.rollout else find_latest_rollout(home, args.cwd)
    if not rollout:
        print("背景信息:      剩余 ?%  (未找到本地 token_count 记录)")
        print("5 小时限额:   ????????????????????????????????  剩余 ?%  (重置时间: 未知)")
        print("7 天限额:     ????????????????????????????????  剩余 ?%  (重置时间: 未知)")
        return 1

    payload = latest_token_count(rollout)
    if not payload:
        print(f"未找到额度记录: {rollout}", file=sys.stderr)
        return 1

    print(format_quota(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
