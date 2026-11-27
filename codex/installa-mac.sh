#!/bin/bash
# Installs the course vault and its two Codex entry points using macOS system tools.
set -euo pipefail

install_copy_genius() {
  local vault="$HOME/Desktop/copy-genius"
  local skills="${CODEX_HOME:-$HOME/.codex}/skills"
  local package launcher name entry target version
  work="$(mktemp -d "${TMPDIR:-/tmp}/copy-genius.XXXXXXXX")"
  # Only the directory allocated by mktemp is removed.
  trap 'rm -rf -- "$work"' EXIT
  printf '%s\n' 'Scarico Copy Genius dal GitHub del corso…'
  curl -fsSL --retry 3 'https://codeload.github.com/copynerdai/copy-genius-certificlaude/tar.gz/refs/heads/main' -o "$work/release.tar.gz"
  tar -xzf "$work/release.tar.gz" -C "$work"
  package="$work/copy-genius-certificlaude-main"
  launcher="$package/plugins/copy-genius"
  version="$(cat "$launcher/framework/VERSION")"

  for name in copy-genius video-ai; do
    entry="$package/codex/skills/$name/SKILL.md"
    target="$skills/$name/SKILL.md"
    test -s "$entry"
    if [[ -e "$target" || -L "$target" ]] && ! cmp -s "$entry" "$target"; then
      printf 'Trovo una skill personalizzata in %s. Verifica la destinazione prima di installare.\n' "$target" >&2
      return 1
    fi
  done
  if [[ -d "$vault" && ! -f "$vault/CLAUDE.md" && -n "$(ls -A "$vault")" ]]; then
    printf 'La cartella %s contiene già file e non sembra un vault Copy Genius. Controllala prima di installare.\n' "$vault" >&2
    return 1
  fi

  # Both installers use the same maintained POSIX phase and protected-data rules.
  awk '
    /^### macOS \/ Linux / {mac = 1; next}
    mac && !block && /^```bash$/ {block = 1; next}
    block && /^```$/ {complete = 1; exit}
    block {print}
    END {if (!complete) exit 1}
  ' "$launcher/commands/copy-genius.md" > "$work/install-vault.sh"
  CLAUDE_PLUGIN_ROOT="$launcher" /bin/bash -eu "$work/install-vault.sh"
  for name in copy-genius video-ai; do
    mkdir -p "$skills/$name"
    if [[ ! -f "$skills/$name/SKILL.md" ]]; then
      install -m 644 "$package/codex/skills/$name/SKILL.md" "$skills/$name/SKILL.md"
    fi
  done
  test "$(cat "$vault/VERSION")" = "$version"
  test -s "$vault/skills/video-ai/tools/produce.py"
  printf 'Copy Genius %s pronto in %s. Apri una nuova conversazione in Codex e scrivi $copy-genius.\n' "$version" "$vault"
  return 0
}

install_copy_genius
