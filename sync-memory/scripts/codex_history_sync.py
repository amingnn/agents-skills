#!/usr/bin/env python3
"""Sync local Codex thread visibility after provider/model/login changes.

Adapted from the MIT-licensed project:
https://github.com/GODGOD126/codex-history-sync-tool
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from collections import OrderedDict
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


def default_codex_home() -> Path:
    return Path.home() / ".codex"


@dataclass
class Paths:
    codex_home: Path
    config_path: Path
    db_path: Path
    backup_dir: Path


def resolve_paths(codex_home: str | None) -> Paths:
    home = Path(codex_home).expanduser() if codex_home else default_codex_home()
    return Paths(
        codex_home=home,
        config_path=home / "config.toml",
        db_path=home / "state_5.sqlite",
        backup_dir=home / "history_sync_backups",
    )


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def parse_current_provider(config_text: str) -> str | None:
    match = re.search(r'(?m)^\s*model_provider\s*=\s*"([^"]+)"', config_text)
    return match.group(1) if match else None


def parse_current_model(config_text: str) -> str | None:
    match = re.search(r'(?m)^\s*model\s*=\s*"([^"]+)"', config_text)
    return match.group(1) if match else None


@contextmanager
def connect_db(path: Path, readonly: bool = False) -> Iterator[sqlite3.Connection]:
    if readonly:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=30)
    else:
        conn = sqlite3.connect(str(path), timeout=30)
        conn.execute("PRAGMA busy_timeout = 30000")
    try:
        yield conn
    finally:
        conn.close()


def get_thread_columns(conn: sqlite3.Connection) -> set[str]:
    return {str(row[1]) for row in conn.execute("PRAGMA table_info(threads)")}


def ensure_environment(paths: Paths) -> None:
    if not paths.config_path.exists():
        raise RuntimeError(f"Missing config file: {paths.config_path}")
    if not paths.db_path.exists():
        raise RuntimeError(f"Missing database file: {paths.db_path}")


def query_provider_counts(conn: sqlite3.Connection) -> OrderedDict[str, int]:
    counts = OrderedDict()
    for provider, count in conn.execute(
        """
        SELECT model_provider, COUNT(*)
        FROM threads
        GROUP BY model_provider
        ORDER BY COUNT(*) DESC, model_provider ASC
        """
    ):
        counts[provider or "(empty)"] = count
    return counts


def query_model_counts(conn: sqlite3.Connection) -> OrderedDict[str, int]:
    counts = OrderedDict()
    for model, count in conn.execute(
        """
        SELECT model, COUNT(*)
        FROM threads
        GROUP BY model
        ORDER BY COUNT(*) DESC, model ASC
        """
    ):
        counts[model or "(empty)"] = count
    return counts


def query_provider_model_counts(conn: sqlite3.Connection) -> list[dict[str, object]]:
    rows = []
    for provider, model, count in conn.execute(
        """
        SELECT model_provider, model, COUNT(*)
        FROM threads
        GROUP BY model_provider, model
        ORDER BY COUNT(*) DESC, model_provider ASC, model ASC
        """
    ):
        rows.append({"provider": provider or "(empty)", "model": model or "(empty)", "count": count})
    return rows


def query_cwd_counts(conn: sqlite3.Connection, limit: int = 20) -> list[dict[str, object]]:
    rows = []
    for cwd, count in conn.execute(
        """
        SELECT cwd, COUNT(*)
        FROM threads
        GROUP BY cwd
        ORDER BY COUNT(*) DESC, cwd ASC
        LIMIT ?
        """,
        (limit,),
    ):
        rows.append({"cwd": cwd or "(empty)", "count": count})
    return rows


def infer_provider_from_db(conn: sqlite3.Connection) -> str | None:
    row = conn.execute(
        """
        SELECT model_provider, COUNT(*)
        FROM threads
        WHERE model_provider IS NOT NULL AND model_provider <> ''
        GROUP BY model_provider
        ORDER BY COUNT(*) DESC, model_provider ASC
        LIMIT 1
        """
    ).fetchone()
    if not row:
        return None
    return str(row[0])


def resolve_current_targets(
    paths: Paths,
    *,
    provider_override: str | None,
    model_override: str | None,
) -> tuple[str | None, str | None, list[str]]:
    config_text = read_text(paths.config_path)
    notes: list[str] = []
    current_provider = provider_override or parse_current_provider(config_text)
    current_model = model_override or parse_current_model(config_text)

    if current_provider:
        return current_provider, current_model, notes

    with connect_db(paths.db_path, readonly=True) as conn:
        inferred_provider = infer_provider_from_db(conn)

    if inferred_provider:
        notes.append(
            "model_provider was not found in config.toml; inferred current provider from existing thread data."
        )
        current_provider = inferred_provider

    return current_provider, current_model, notes


def count_mismatched(conn: sqlite3.Connection, column: str, expected: str | None) -> int | None:
    if not expected:
        return None
    return int(
        conn.execute(
            f"SELECT COUNT(*) FROM threads WHERE {column} IS NULL OR {column} <> ?",
            (expected,),
        ).fetchone()[0]
    )


def count_sync_candidates(
    conn: sqlite3.Connection,
    *,
    current_provider: str | None,
    current_model: str | None,
    columns: set[str],
) -> int:
    where_parts: list[str] = []
    params: list[str] = []
    if current_provider:
        where_parts.append("(model_provider IS NULL OR model_provider <> ?)")
        params.append(current_provider)
    if "model" in columns and current_model:
        where_parts.append("(model IS NULL OR model <> ?)")
        params.append(current_model)
    if not where_parts:
        return 0
    return int(conn.execute(f"SELECT COUNT(*) FROM threads WHERE {' OR '.join(where_parts)}", params).fetchone()[0])


def list_backups(paths: Paths, limit: int = 20) -> list[dict[str, str]]:
    if not paths.backup_dir.exists():
        return []
    files = sorted(
        paths.backup_dir.glob("state_5.sqlite.*.bak"),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )
    output = []
    for item in files[:limit]:
        output.append(
            {
                "name": item.name,
                "path": str(item),
                "modified_at": datetime.fromtimestamp(item.stat().st_mtime).isoformat(timespec="seconds"),
            }
        )
    return output


def get_status(
    paths: Paths,
    *,
    provider_override: str | None = None,
    model_override: str | None = None,
) -> dict[str, object]:
    ensure_environment(paths)
    current_provider, current_model, notes = resolve_current_targets(
        paths,
        provider_override=provider_override,
        model_override=model_override,
    )

    with connect_db(paths.db_path, readonly=True) as conn:
        columns = get_thread_columns(conn)
        counts = query_provider_counts(conn)
        model_counts = query_model_counts(conn) if "model" in columns else OrderedDict()
        provider_model_counts = query_provider_model_counts(conn) if "model" in columns else []
        cwd_counts = query_cwd_counts(conn) if "cwd" in columns else []
        total_threads = conn.execute("SELECT COUNT(*) FROM threads").fetchone()[0]
        provider_movable = count_mismatched(conn, "model_provider", current_provider)
        model_movable = count_mismatched(conn, "model", current_model) if "model" in columns else None
        moved_if_sync = count_sync_candidates(
            conn,
            current_provider=current_provider,
            current_model=current_model,
            columns=columns,
        )

    return {
        "codex_home": str(paths.codex_home),
        "config_path": str(paths.config_path),
        "db_path": str(paths.db_path),
        "backup_dir": str(paths.backup_dir),
        "current_provider": current_provider,
        "current_model": current_model,
        "notes": notes,
        "total_threads": total_threads,
        "movable_threads": moved_if_sync,
        "provider_movable_threads": provider_movable,
        "model_movable_threads": model_movable,
        "provider_counts": [{"provider": key, "count": value} for key, value in counts.items()],
        "model_counts": [{"model": key, "count": value} for key, value in model_counts.items()],
        "provider_model_counts": provider_model_counts,
        "cwd_counts": cwd_counts,
        "backups": list_backups(paths),
    }


def make_backup(paths: Paths, label: str) -> Path:
    paths.backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = paths.backup_dir / f"state_5.sqlite.{label}.{timestamp}.bak"
    with connect_db(paths.db_path, readonly=True) as source, connect_db(backup_path, readonly=False) as target:
        source.backup(target)
    return backup_path


def checkpoint(conn: sqlite3.Connection) -> tuple[int, int, int]:
    row = conn.execute("PRAGMA wal_checkpoint(FULL)").fetchone()
    return int(row[0]), int(row[1]), int(row[2])


def sync_to_current_target(
    paths: Paths,
    *,
    provider_override: str | None = None,
    model_override: str | None = None,
) -> dict[str, object]:
    status_before = get_status(paths, provider_override=provider_override, model_override=model_override)
    current_provider = status_before.get("current_provider")
    current_provider = str(current_provider) if current_provider else None
    current_model = status_before.get("current_model")
    current_model = str(current_model) if current_model else None
    if not current_provider and not current_model:
        raise RuntimeError("Could not determine current provider or model. Use --provider and/or --model.")

    backup_path = make_backup(paths, "pre-sync")

    with connect_db(paths.db_path, readonly=False) as conn:
        columns = get_thread_columns(conn)
        before_counts = query_provider_counts(conn)
        before_model_counts = query_model_counts(conn) if "model" in columns else OrderedDict()

        set_parts: list[str] = []
        set_params: list[str] = []
        where_parts: list[str] = []
        where_params: list[str] = []
        synced_fields: list[str] = []

        if current_provider:
            set_parts.append("model_provider = ?")
            set_params.append(current_provider)
            where_parts.append("(model_provider IS NULL OR model_provider <> ?)")
            where_params.append(current_provider)
            synced_fields.append("model_provider")

        if "model" in columns and current_model:
            set_parts.append("model = ?")
            set_params.append(current_model)
            where_parts.append("(model IS NULL OR model <> ?)")
            where_params.append(current_model)
            synced_fields.append("model")

        updated_rows = conn.execute(
            f"UPDATE threads SET {', '.join(set_parts)} WHERE {' OR '.join(where_parts)}",
            (*set_params, *where_params),
        ).rowcount
        conn.commit()
        checkpoint_result = checkpoint(conn)
        after_counts = query_provider_counts(conn)
        after_model_counts = query_model_counts(conn) if "model" in columns else OrderedDict()

    return {
        "action": "sync",
        "current_provider": current_provider,
        "current_model": current_model,
        "notes": status_before.get("notes", []),
        "synced_fields": synced_fields,
        "updated_rows": updated_rows,
        "provider_movable_threads": status_before["provider_movable_threads"],
        "model_movable_threads": status_before["model_movable_threads"],
        "backup_path": str(backup_path),
        "before_counts": [{"provider": key, "count": value} for key, value in before_counts.items()],
        "after_counts": [{"provider": key, "count": value} for key, value in after_counts.items()],
        "before_model_counts": [{"model": key, "count": value} for key, value in before_model_counts.items()],
        "after_model_counts": [{"model": key, "count": value} for key, value in after_model_counts.items()],
        "checkpoint": {
            "busy": checkpoint_result[0],
            "log_frames": checkpoint_result[1],
            "checkpointed_frames": checkpoint_result[2],
        },
    }


def resolve_backup(paths: Paths, requested_path: str | None) -> Path:
    if requested_path:
        backup = Path(requested_path).expanduser()
    else:
        backups = list_backups(paths, limit=1)
        if not backups:
            raise RuntimeError("No backup files were found.")
        backup = Path(backups[0]["path"])
    if not backup.exists():
        raise RuntimeError(f"Backup file does not exist: {backup}")
    return backup


def restore_backup(paths: Paths, backup_path: str | None) -> dict[str, object]:
    ensure_environment(paths)
    chosen_backup = resolve_backup(paths, backup_path)
    restore_snapshot = make_backup(paths, "pre-restore")

    with connect_db(chosen_backup, readonly=True) as source, connect_db(paths.db_path, readonly=False) as target:
        source.backup(target)
        checkpoint_result = checkpoint(target)

    status_after = get_status(paths)
    return {
        "action": "restore",
        "restored_from": str(chosen_backup),
        "safety_backup": str(restore_snapshot),
        "checkpoint": {
            "busy": checkpoint_result[0],
            "log_frames": checkpoint_result[1],
            "checkpointed_frames": checkpoint_result[2],
        },
        "status": status_after,
    }


def to_json(payload: dict[str, object]) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2)


def main() -> int:
    parser = argparse.ArgumentParser(description="Codex history sync helper")
    parser.add_argument("--codex-home", help="Override Codex home directory")
    parser.add_argument("--provider", help="Override current model_provider")
    parser.add_argument("--model", help="Override current model")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")

    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("status", help="Show current provider/thread status")
    subparsers.add_parser("sync", help="Move thread provider/model to the current target")
    restore_parser = subparsers.add_parser("restore", help="Restore from a backup")
    restore_parser.add_argument("--backup", help="Backup file path; newest backup is used when omitted")
    subparsers.add_parser("backup", help="Create a manual backup")

    args = parser.parse_args()
    paths = resolve_paths(args.codex_home)

    try:
        if args.command == "status":
            payload = get_status(paths, provider_override=args.provider, model_override=args.model)
        elif args.command == "sync":
            payload = sync_to_current_target(paths, provider_override=args.provider, model_override=args.model)
        elif args.command == "restore":
            payload = restore_backup(paths, args.backup)
        elif args.command == "backup":
            ensure_environment(paths)
            payload = {"action": "backup", "backup_path": str(make_backup(paths, "manual"))}
        else:
            raise RuntimeError(f"Unsupported command: {args.command}")
    except Exception as exc:
        error_payload = {"ok": False, "error": str(exc)}
        if args.json:
            print(to_json(error_payload))
        else:
            print(error_payload["error"])
        return 1

    if isinstance(payload, dict):
        payload["ok"] = True

    if args.json:
        print(to_json(payload))
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
