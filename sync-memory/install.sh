#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_BASE="${CODEX_HOME:-$HOME/.codex}/skills"
TARGET_DIR="${TARGET_BASE}/sync-memory"

mkdir -p "${TARGET_BASE}"
rm -rf "${TARGET_DIR}"
cp -R "${SCRIPT_DIR}" "${TARGET_DIR}"
chmod +x "${TARGET_DIR}/install.sh" "${TARGET_DIR}/scripts/memory_sync.py" "${TARGET_DIR}/scripts/codex_history_sync.py"
chmod +x "${TARGET_DIR}/scripts/quota_status.py"

AGENTS_FILE="${CODEX_HOME:-$HOME/.codex}/AGENTS.md"
mkdir -p "$(dirname "${AGENTS_FILE}")"
touch "${AGENTS_FILE}"

START_MARKER="<!-- sync-memory quota footer:start -->"
END_MARKER="<!-- sync-memory quota footer:end -->"
BLOCK="$(cat <<'EOF'
<!-- sync-memory quota footer:start -->
## Codex Quota Footer

When the user asks to turn quota display on or off in natural language, perform the
operation immediately:

- If the user says "打开额度", "开启额度", "显示额度", "打开额度输出", or a close
  equivalent, run:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/quota_status.py" on
```

- If the user says "关闭额度", "隐藏额度", "不要显示额度", "关闭额度输出", or a close
  equivalent, run:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/quota_status.py" off
```

After toggling, briefly tell the user the quota footer is enabled or disabled.

At the end of every final response to the user, run the quota footer script. The footer
must come from the Python script stdout; do not calculate, summarize, or rewrite quota
values in the model response. Immediately before writing the final response, run:

```bash
python3 "${CODEX_HOME:-$HOME/.codex}/skills/sync-memory/scripts/quota_status.py" --cwd "$PWD"
```

If stdout is non-empty, append it exactly under a short `额度` label. If stdout is empty,
the quota footer switch is off and no quota label or quota text should be appended. If
the command fails or no local token_count event exists, say the quota is unavailable
instead of guessing. Do not include this footer in interim commentary updates.
<!-- sync-memory quota footer:end -->
EOF
)"

python3 - "${AGENTS_FILE}" "${START_MARKER}" "${END_MARKER}" "${BLOCK}" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
start = sys.argv[2]
end = sys.argv[3]
block = sys.argv[4]
text = path.read_text(encoding="utf-8")

if start in text and end in text:
    before, rest = text.split(start, 1)
    _, after = rest.split(end, 1)
    text = before.rstrip() + "\n\n" + block + "\n" + after.lstrip()
else:
    text = text.rstrip() + ("\n\n" if text.strip() else "") + block + "\n"

path.write_text(text, encoding="utf-8")
PY

echo "Installed skill to: ${TARGET_DIR}"
echo "Installed quota footer instructions to: ${AGENTS_FILE}"
echo "Test with:"
echo "  python3 \"${TARGET_DIR}/scripts/memory_sync.py\" init"
echo "  python3 \"${TARGET_DIR}/scripts/quota_status.py\" --cwd \"\$PWD\""
echo "Toggle with:"
echo "  python3 \"${TARGET_DIR}/scripts/quota_status.py\" on"
echo "  python3 \"${TARGET_DIR}/scripts/quota_status.py\" off"
echo "  python3 \"${TARGET_DIR}/scripts/quota_status.py\" status"
