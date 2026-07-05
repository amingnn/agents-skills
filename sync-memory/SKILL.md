---
name: sync-memory
description: Share local development memory across different ChatGPT Plus, Codex, or OpenAI login accounts on the same machine, and repair local Codex thread visibility after provider/model/login switches. Use when the user asks to sync memory between accounts, preserve project/development context after switching accounts, import account-specific notes into a shared memory, record reusable coding preferences or project facts, make one account's development memory available to another account, resume work after switching accounts, or recover old local sidebar history that disappeared after a login/provider/model change. On the first substantial user message in a fresh session, proactively restore relevant shared/project memory one time when local shared-memory files exist, then continue normally without re-reading on every turn.
---

# Sync Memory

## Overview

Use this skill to maintain a local shared memory layer that is independent of the currently logged-in Plus/Codex account. It cannot read or write a provider's private built-in account memory directly; instead, it creates and maintains shared Markdown files under the user's local Codex directory so any account on the same machine can use the same development context.

Assume the script lives at:

```bash
SKILL_DIR="${CODEX_HOME:-$HOME/.codex}/skills/sync-memory"
```

Default storage:

- Shared root: `${CODEX_HOME:-$HOME/.codex}/shared-memory`
- Canonical memory: `${CODEX_HOME:-$HOME/.codex}/shared-memory/shared-memory.md`
- Account-specific imports: `${CODEX_HOME:-$HOME/.codex}/shared-memory/accounts/<account>.md`
- Project-specific memory: `${CODEX_HOME:-$HOME/.codex}/shared-memory/projects/<project>.md`
- Portable context packs: `${CODEX_HOME:-$HOME/.codex}/shared-memory/exports/<project>-context-*.md`
- History sync backups: `${CODEX_HOME:-$HOME/.codex}/history_sync_backups`
- Quota footer script: `${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/quota_status.py`

## Core Workflow

1. Initialize storage before first use:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/memory_sync.py" init
```

2. After switching accounts, use the unified one-time recovery entrypoint:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/memory_sync.py" after-switch --cwd "$PWD"
```

This restores shared memory once, checks whether local sidebar history needs repair, and avoids re-reading memory on every later turn.

3. On the first substantial user message in a fresh session, proactively restore memory one time instead of waiting for the user to mention this skill:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/memory_sync.py" restore-once --cwd "$PWD"
```

4. If project inference fails or the user names a project explicitly, read the targeted project memory:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/memory_sync.py" show --limit 120
```

5. When the user says they are switching accounts, preparing account B, or wants account B to use account A's memory, create or refresh an account view:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/memory_sync.py" prepare-account --account ACCOUNT_NAME
```

6. When the user provides notes from another account, import them with provenance:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/memory_sync.py" import --account ACCOUNT_NAME --file /path/to/notes.md
```

7. When a useful durable fact appears, record it as a concise note:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/memory_sync.py" note --account ACCOUNT_NAME --project PROJECT_NAME --text "Durable fact or preference."
```

8. When the user wants this project to remain understandable after switching accounts, register the project path and summary:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/memory_sync.py" project-init --project PROJECT_NAME --path /absolute/project/path --summary "One-line description"
```

9. Before switching from account A to account B, export a portable project context pack:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/memory_sync.py" context-pack --project PROJECT_NAME --account ACCOUNT_NAME
```

10. When the user says old local Codex threads disappeared from the sidebar after switching account/provider/model, inspect local thread visibility first:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/codex_history_sync.py" --json status
```

11. If the user wants old local threads to appear under the current target again, sync the local thread metadata:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/codex_history_sync.py" --json sync
```

12. If the sync result is not desired, restore from the newest backup:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/codex_history_sync.py" --json restore
```

13. To show the compact quota footer manually. Quota values and bars must come from
    this Python script stdout, not from model-side estimation:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/quota_status.py" --cwd "$PWD"
```

14. To control whether the final-response quota footer is shown:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/quota_status.py" on
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/quota_status.py" off
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/quota_status.py" status
```

When the switch is off, the default quota command exits successfully with empty stdout.
If the user says natural-language phrases such as "打开额度", "开启额度", "显示额度",
"关闭额度", "隐藏额度", or "不要显示额度", run the matching `on` or `off` command
for them instead of asking them to run it manually.

## Automatic Restore Behavior

Treat a fresh session after an account switch as a one-time restore moment, not a per-turn workflow.

- Prefer `after-switch` as the single entrypoint after switching accounts.
- Before answering the first substantial user request in a fresh session, attempt `restore-once` if `after-switch` is not being used.
- Restore memory only once for that fresh session.
- After that first restore, rely on the conversation's own context and do not re-read memory on every later turn.
- If no shared memory exists, continue normally and do not block on this skill.
- If the user clearly starts a brand-new unrelated task, avoid forcing old memory into the task.
- If the restored memory appears stale, verify against the repository before relying on it.
- Let `after-switch` inspect local history safely by default; only mutate the local thread database when the user opts into `--sync-history` or clearly wants old sidebar threads restored.

## What To Store

Store durable development context that will help future sessions:

- Project goals, architecture decisions, conventions, commands, and environment setup.
- User preferences for workflow, language, tone, test style, and review style.
- Recurring gotchas, known failing tests, dependency quirks, and deployment notes.
- Links or file paths to canonical project docs.

Do not store secrets, API keys, passwords, recovery codes, private tokens, or personal data that is not needed for development. If a user asks to store sensitive values, store a placeholder and remind them to use a secret manager.

## Reading Strategy

When using shared memory for a task:

- Read the newest relevant entries first.
- Prefer project-specific memory over general memory when both exist.
- Treat imported account memory as context, not truth; verify against the current repository before making code changes.
- If memory conflicts with the repository, follow the repository and optionally record the correction.

## Cross-Account Boundary

This skill can preserve durable project memory and a curated project context across accounts on the same machine, but it cannot transfer hidden OpenAI product state.

It can carry across accounts:

- Durable notes you explicitly saved.
- Project-specific summaries, commands, architecture notes, and conventions.
- Imported notes from account A.
- A generated project context pack that account B can read.

It cannot carry across accounts:

- The provider's private built-in saved memory for account A.
- Raw hidden chat state, invisible summarization state, or exact conversation continuation.
- Automatic access to all past chats from another account unless you export/import them yourself.

## History Visibility Boundary

The bundled history-sync workflow restores visibility of old local Codex threads that are already on this machine.

It can do:

- Inspect the local `state_5.sqlite` thread database.
- Re-assign local thread `model_provider` and `model` values to the current target so older threads appear again in the sidebar.
- Create backups before changing or restoring the local thread database.

It cannot do:

- Download cloud chat history from another OpenAI account.
- Recover deleted local thread databases.
- Merge hidden server-side account state across different accounts.

Prefer `status` before `sync`, and recommend closing Codex Desktop before mutating the local thread database.

## Resources

- `scripts/memory_sync.py`: deterministic CLI for initializing storage, running a one-time `after-switch` recovery flow, restoring memory once on fresh sessions, importing notes, appending durable facts, preparing account views, registering projects, and exporting portable context packs.
- `scripts/codex_history_sync.py`: local thread visibility repair workflow adapted from `GODGOD126/codex-history-sync-tool`, with compatibility for newer Codex config layouts.
- `scripts/quota_status.py`: reads the latest local rollout `token_count` event and prints a Chinese quota footer with context, 5-hour, and 7-day remaining percentages.
- `references/memory-policy.md`: concise policy for what to store, what to avoid, and how to resolve conflicts.
- `references/history-sync-integration.md`: integration notes, safety rules, and compatibility boundaries for local thread visibility repair.
