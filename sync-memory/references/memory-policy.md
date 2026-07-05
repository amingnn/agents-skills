# Shared Memory Policy

## Purpose

Use local shared memory to carry durable development context across login accounts on the same machine. This is not a replacement for platform built-in memory and does not bypass account isolation.

## Safe Content

- Project names, goals, architecture notes, local commands, test commands, and repository conventions.
- User preferences for coding style, communication language, explanation depth, and review workflow.
- Non-secret environment notes, such as required tool versions or simulator/device defaults.
- Known issues, TODOs, migration notes, and links to local documentation.

## Unsafe Content

Do not store:

- Passwords, API keys, OAuth tokens, recovery codes, SSH private keys, cookies, or session data.
- Full private customer data, personal identifiers, financial records, or medical/legal records.
- Anything the user says should stay only in one account or one project.

Use placeholders such as `[secret stored in password manager]`.

## Conflict Rules

1. Current repository state beats memory.
2. Newer explicit user instruction beats older memory.
3. Project-specific memory beats general memory.
4. If two entries conflict and neither can be verified, ask before relying on either.

## Maintenance

Keep entries concise. Prefer one durable fact per bullet. When a fact is superseded, append a correction rather than silently deleting history unless the user asks to remove it.
