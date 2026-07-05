# History Sync Integration

This skill bundles a local-thread visibility repair workflow adapted from the MIT-licensed project:

- Source repository: https://github.com/GODGOD126/codex-history-sync-tool

## What It Solves

Use history sync when the user switches login method, provider, or model and then discovers that old local Codex threads still exist on disk but no longer appear in the desktop sidebar.

This is different from shared memory:

- Shared memory restores curated durable notes and project context.
- History sync rewrites local thread metadata in `state_5.sqlite` so older threads appear under the current target provider/model again.

## Safety Rules

- Prefer `status` first.
- Recommend closing Codex Desktop before `sync` or `restore`.
- `sync` mutates the local state database.
- Always keep the automatic backup path from the command output.
- Do not run `sync` unless the user actually wants old local threads to show under the current target.

## Compatibility Note

Some current Codex configs no longer store `model_provider` in `config.toml`. The bundled script handles this by:

1. Reading `model_provider` from config when available.
2. Falling back to the most common non-empty provider already present in the thread database.
3. Allowing explicit overrides via `--provider` and `--model`.
