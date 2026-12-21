#!/bin/bash
# Installs the skill without the plugin system: links (or with --copy, copies) it into ~/.claude/skills/qa-proof.
set -e
SRC="$(cd "$(dirname "$0")" && pwd)/qa-proof/skills/qa-proof"
DEST="$HOME/.claude/skills/qa-proof"
if [ "$1" = "--agents" ]; then  # optional read-only agents, used with `agents readonly`
  mkdir -p "$HOME/.claude/agents"; cp "$SRC"/agents/*.md "$HOME/.claude/agents/"; echo "qa-proof agents installed in $HOME/.claude/agents"; exit 0; fi
chmod +x "$SRC"/scripts/*.sh
mkdir -p "$HOME/.claude/skills"
if [ "$1" = "--copy" ]; then rm -rf "$DEST"; cp -R "$SRC" "$DEST"; else ln -sfn "$SRC" "$DEST"; fi
echo "qa-proof installed at $DEST"
