#!/usr/bin/env python3
"""Manage local shared development memory across login accounts."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

try:
    from codex_history_sync import get_status as get_history_status
    from codex_history_sync import resolve_paths as resolve_history_paths
    from codex_history_sync import sync_to_current_target as sync_history_to_current_target
except Exception:
    get_history_status = None
    resolve_history_paths = None
    sync_history_to_current_target = None


def memory_root() -> Path:
    base = os.environ.get("CODEX_HOME")
    if base:
        return Path(base).expanduser() / "shared-memory"
    return Path.home() / ".codex" / "shared-memory"


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", value.strip()).strip("-._")
    return slug.lower() or "default"


def now_stamp() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


def paths() -> dict[str, Path]:
    root = memory_root()
    return {
        "root": root,
        "shared": root / "shared-memory.md",
        "accounts": root / "accounts",
        "projects": root / "projects",
        "exports": root / "exports",
    }


def ensure_storage() -> dict[str, Path]:
    p = paths()
    p["accounts"].mkdir(parents=True, exist_ok=True)
    p["projects"].mkdir(parents=True, exist_ok=True)
    p["exports"].mkdir(parents=True, exist_ok=True)
    if not p["shared"].exists():
        p["shared"].write_text(
            "# Shared Development Memory\n\n"
            "This file is local to this machine and can be used by any logged-in account.\n\n"
            "## Durable Notes\n\n",
            encoding="utf-8",
        )
    return p


def account_path(account: str) -> Path:
    return ensure_storage()["accounts"] / f"{slugify(account)}.md"


def project_path(project: str) -> Path:
    return ensure_storage()["projects"] / f"{slugify(project)}.md"


def read_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def append_block(path: Path, title: str, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(f"# {title}\n\n", encoding="utf-8")
    with path.open("a", encoding="utf-8") as handle:
        handle.write("\n")
        for line in lines:
            handle.write(f"{line}\n")


def cmd_init(_: argparse.Namespace) -> int:
    p = ensure_storage()
    print(f"Initialized shared memory at: {p['root']}")
    print(f"Canonical memory file: {p['shared']}")
    return 0


def cmd_status(_: argparse.Namespace) -> int:
    p = ensure_storage()
    accounts = sorted(p["accounts"].glob("*.md"))
    projects = sorted(p["projects"].glob("*.md"))
    print(f"Root: {p['root']}")
    print(f"Shared: {p['shared']}")
    print(f"Accounts: {len(accounts)}")
    for item in accounts:
        print(f"  - {item.stem}")
    print(f"Projects: {len(projects)}")
    for item in projects:
        print(f"  - {item.stem}")
    return 0


def cmd_note(args: argparse.Namespace) -> int:
    p = ensure_storage()
    account = args.account or "unknown-account"
    stamp = now_stamp()
    heading = f"### {stamp}"
    lines = [heading, f"- Account: {account}", f"- Memory: {args.text}"]
    if args.project:
        lines.insert(2, f"- Project: {args.project}")

    append_block(p["shared"], "Shared Development Memory", lines)
    append_block(account_path(account), f"Account Memory: {account}", lines)
    if args.project:
        append_block(project_path(args.project), f"Project Memory: {args.project}", lines)

    print(f"Recorded memory in: {p['shared']}")
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    p = ensure_storage()
    source = Path(args.file).expanduser().resolve()
    if not source.exists():
        print(f"Import file does not exist: {source}", file=sys.stderr)
        return 2

    content = source.read_text(encoding=args.encoding)
    account = args.account or source.stem
    stamp = now_stamp()
    lines = [
        f"## Imported from {account} at {stamp}",
        f"- Source file: {source}",
    ]
    if args.project:
        lines.append(f"- Project: {args.project}")
    lines.extend(["", content.rstrip(), ""])

    append_block(p["shared"], "Shared Development Memory", lines)
    append_block(account_path(account), f"Account Memory: {account}", lines)
    if args.project:
        append_block(project_path(args.project), f"Project Memory: {args.project}", lines)

    print(f"Imported {source} into shared memory for account: {account}")
    return 0


def cmd_prepare_account(args: argparse.Namespace) -> int:
    p = ensure_storage()
    account_file = account_path(args.account)
    if not account_file.exists():
        account_file.write_text(
            f"# Account Memory: {args.account}\n\n"
            f"Prepared at {now_stamp()}.\n\n"
            "Read the canonical shared memory file for cross-account context:\n\n"
            f"- {p['shared']}\n\n",
            encoding="utf-8",
        )
    append_block(
        account_file,
        f"Account Memory: {args.account}",
        [
            f"## Prepared at {now_stamp()}",
            f"- Canonical shared memory: {p['shared']}",
        ],
    )
    print(f"Prepared account memory view: {account_file}")
    return 0


def cmd_project_init(args: argparse.Namespace) -> int:
    project_file = project_path(args.project)
    project_root = Path(args.path).expanduser().resolve() if args.path else None
    if project_file.exists() and not args.force:
        print(f"Project memory already exists: {project_file}")
        print("Use --force to append a fresh project header.")
        return 0

    lines = [
        f"## Project Registered at {now_stamp()}",
        f"- Project: {args.project}",
    ]
    if project_root:
        lines.append(f"- Path: {project_root}")
    if args.summary:
        lines.append(f"- Summary: {args.summary}")
    lines.extend(
        [
            "",
            "### Working Notes",
            "- Architecture:",
            "- Commands:",
            "- Conventions:",
            "- Risks:",
        ]
    )
    append_block(project_file, f"Project Memory: {args.project}", lines)
    print(f"Initialized project memory: {project_file}")
    return 0


def infer_project_name(project: str | None, cwd_value: str | None) -> str | None:
    if project:
        return project
    if cwd_value:
        cwd_path = Path(cwd_value).expanduser().resolve()
    else:
        cwd_path = Path.cwd()
    name = cwd_path.name.strip()
    return name or None


def read_tail(path: Path, limit: int | None) -> str:
    if not path.exists():
        return ""
    lines = path.read_text(encoding="utf-8").splitlines()
    if limit and limit > 0:
        lines = lines[-limit:]
    return "\n".join(lines)


def emit_restore_once(project: str | None, account: str | None, limit: int) -> bool:
    selected_paths: list[tuple[str, Path]] = [("Shared Memory", paths()["shared"])]
    if project:
        selected_paths.append(("Project Memory", project_path(project)))
    if account:
        selected_paths.append(("Account Memory", account_path(account)))

    found_any = False
    for label, target in selected_paths:
        if not target.exists():
            continue
        found_any = True
        print(f"## {label}")
        print(f"File: {target}")
        print("")
        print(read_tail(target, limit) or "(empty)")
        print("")
    return found_any


def cmd_show(args: argparse.Namespace) -> int:
    ensure_storage()
    target = paths()["shared"]
    if args.account:
        target = account_path(args.account)
    if args.project:
        target = project_path(args.project)

    content = read_tail(target, args.limit)
    print(f"File: {target}")
    print("")
    print(content if content else "(empty)")
    return 0


def cmd_restore_once(args: argparse.Namespace) -> int:
    ensure_storage()
    project = infer_project_name(args.project, args.cwd)
    found_any = emit_restore_once(project, args.account, args.limit)

    if not found_any:
        print("No shared memory files found for automatic restore.")
        if project:
            print(f"Inferred project: {project}")
        return 0

    if project:
        print(f"Restore-once completed for project: {project}")
    else:
        print("Restore-once completed for shared memory.")
    return 0


def print_history_summary(payload: dict[str, object]) -> None:
    provider = payload.get("current_provider") or "(unknown)"
    model = payload.get("current_model") or "(unknown)"
    total_threads = int(payload.get("total_threads") or 0)
    movable_threads = int(payload.get("movable_threads") or 0)

    print("## Local History Check")
    print(f"Current target: provider={provider}, model={model}")
    print(f"Total local threads: {total_threads}")
    print(f"Threads needing re-link for current target: {movable_threads}")

    notes = payload.get("notes") or []
    if isinstance(notes, list):
        for note in notes:
            print(f"Note: {note}")

    if movable_threads > 0:
        print("Recommendation: close Codex Desktop, then run local history sync if you want old threads to reappear.")
    else:
        print("No local history repair is currently needed.")
    print("")


def cmd_after_switch(args: argparse.Namespace) -> int:
    ensure_storage()
    project = infer_project_name(args.project, args.cwd)

    print("## After Switch")
    print(f"Timestamp: {now_stamp()}")
    if project:
        print(f"Project: {project}")
    if args.account:
        print(f"Account label: {args.account}")
    print("")

    restored = emit_restore_once(project, args.account, args.limit)
    if not restored:
        print("No shared memory files found for one-time restore.")
        if project:
            print(f"Inferred project: {project}")
        print("")
    else:
        print("Restore-once phase completed.")
        print("")

    if args.skip_history:
        print("Skipped local history check.")
        return 0

    if not (get_history_status and resolve_history_paths):
        print("Local history integration is unavailable in this installation.")
        return 0

    history_paths = resolve_history_paths(args.codex_home)
    status = get_history_status(
        history_paths,
        provider_override=args.provider,
        model_override=args.model,
    )
    print_history_summary(status)

    if not args.sync_history:
        return 0

    if not sync_history_to_current_target:
        print("Local history sync execution is unavailable in this installation.")
        return 0

    result = sync_history_to_current_target(
        history_paths,
        provider_override=args.provider,
        model_override=args.model,
    )
    print("## Local History Sync")
    print(f"Updated rows: {result.get('updated_rows', 0)}")
    print(f"Backup: {result.get('backup_path', '(unknown)')}")
    print("History sync completed.")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    p = ensure_storage()
    output = (
        Path(args.output).expanduser().resolve()
        if args.output
        else p["exports"] / f"shared-memory-{datetime.now().strftime('%Y%m%d-%H%M%S')}.md"
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(p["shared"], output)
    print(f"Exported shared memory snapshot: {output}")
    return 0


def cmd_context_pack(args: argparse.Namespace) -> int:
    p = ensure_storage()
    output = (
        Path(args.output).expanduser().resolve()
        if args.output
        else p["exports"] / f"{slugify(args.project)}-context-{datetime.now().strftime('%Y%m%d-%H%M%S')}.md"
    )
    output.parent.mkdir(parents=True, exist_ok=True)

    project_file = project_path(args.project)
    shared_text = read_text(p["shared"]).strip()
    project_text = read_text(project_file).strip()
    account_text = read_text(account_path(args.account)).strip() if args.account else ""

    sections = [
        f"# Context Pack: {args.project}",
        "",
        f"- Generated: {now_stamp()}",
        f"- Project: {args.project}",
    ]
    if args.account:
        sections.append(f"- Account: {args.account}")
    sections.extend(
        [
            "",
            "Use this file as the portable project memory when switching accounts.",
            "It preserves durable local context, but not hidden platform chat state.",
            "",
            "## Shared Memory",
            "",
            shared_text or "(empty)",
            "",
            "## Project Memory",
            "",
            project_text or "(empty)",
        ]
    )
    if args.account:
        sections.extend(
            [
                "",
                "## Account Memory",
                "",
                account_text or "(empty)",
            ]
        )

    output.write_text("\n".join(sections) + "\n", encoding="utf-8")
    print(f"Exported context pack: {output}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage local shared development memory.")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="Create shared memory folders and files.")
    init.set_defaults(func=cmd_init)

    status = sub.add_parser("status", help="Show configured shared memory files.")
    status.set_defaults(func=cmd_status)

    note = sub.add_parser("note", help="Append a durable memory note.")
    note.add_argument("--text", required=True, help="Concise durable memory text.")
    note.add_argument("--account", help="Source account label.")
    note.add_argument("--project", help="Optional project label.")
    note.set_defaults(func=cmd_note)

    import_cmd = sub.add_parser("import", help="Import notes from a Markdown/text file.")
    import_cmd.add_argument("--file", required=True, help="File containing notes to import.")
    import_cmd.add_argument("--account", help="Source account label.")
    import_cmd.add_argument("--project", help="Optional project label.")
    import_cmd.add_argument("--encoding", default="utf-8", help="Input file encoding.")
    import_cmd.set_defaults(func=cmd_import)

    prepare = sub.add_parser("prepare-account", help="Create an account-specific view.")
    prepare.add_argument("--account", required=True, help="Account label to prepare.")
    prepare.set_defaults(func=cmd_prepare_account)

    project_init = sub.add_parser("project-init", help="Create or refresh a project memory file.")
    project_init.add_argument("--project", required=True, help="Project label.")
    project_init.add_argument("--path", help="Optional local project path.")
    project_init.add_argument("--summary", help="Optional one-line project summary.")
    project_init.add_argument("--force", action="store_true", help="Append a new project header even if the file exists.")
    project_init.set_defaults(func=cmd_project_init)

    show = sub.add_parser("show", help="Print shared, account, or project memory.")
    show.add_argument("--account", help="Show memory for an account label.")
    show.add_argument("--project", help="Show memory for a project label.")
    show.add_argument("--limit", type=int, default=160, help="Number of trailing lines to print. Use 0 for all.")
    show.set_defaults(func=cmd_show)

    restore_once = sub.add_parser(
        "restore-once",
        aliases=["auto-read"],
        help="Restore shared and inferred project memory one time for a fresh session.",
    )
    restore_once.add_argument("--project", help="Optional project label. Defaults to current directory name.")
    restore_once.add_argument("--cwd", help="Optional working directory used to infer the project name.")
    restore_once.add_argument("--account", help="Optional account label to include.")
    restore_once.add_argument("--limit", type=int, default=120, help="Number of trailing lines to print from each file.")
    restore_once.set_defaults(func=cmd_restore_once)

    after_switch = sub.add_parser(
        "after-switch",
        help="One-time post-switch workflow: restore memory, inspect local history, and optionally sync it.",
    )
    after_switch.add_argument("--project", help="Optional project label. Defaults to current directory name.")
    after_switch.add_argument("--cwd", help="Optional working directory used to infer the project name.")
    after_switch.add_argument("--account", help="Optional account label to include.")
    after_switch.add_argument("--limit", type=int, default=120, help="Number of trailing lines to print from each memory file.")
    after_switch.add_argument("--skip-history", action="store_true", help="Skip local history inspection.")
    after_switch.add_argument("--sync-history", action="store_true", help="Also sync local thread visibility to the current target.")
    after_switch.add_argument("--codex-home", help="Optional Codex home override for local history operations.")
    after_switch.add_argument("--provider", help="Optional provider override for local history operations.")
    after_switch.add_argument("--model", help="Optional model override for local history operations.")
    after_switch.set_defaults(func=cmd_after_switch)

    export = sub.add_parser("export", help="Export canonical shared memory to a snapshot.")
    export.add_argument("--output", help="Optional output Markdown path.")
    export.set_defaults(func=cmd_export)

    context_pack = sub.add_parser("context-pack", help="Export a portable context pack for a project.")
    context_pack.add_argument("--project", required=True, help="Project label.")
    context_pack.add_argument("--account", help="Optional account label to include.")
    context_pack.add_argument("--output", help="Optional output Markdown path.")
    context_pack.set_defaults(func=cmd_context_pack)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
