#!/usr/bin/env bash
set -euo pipefail

TARGET="all"
SCOPE="project"
PROJECT_PATH="$(pwd)"
INIT_WORKSPACE=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) TARGET="$2"; shift 2 ;;
    --scope) SCOPE="$2"; shift 2 ;;
    --project) PROJECT_PATH="$2"; shift 2 ;;
    --init-workspace) INIT_WORKSPACE=true; shift ;;
    -h|--help)
      echo "Usage: ./install.sh [--target all|antigravity|claude|codex] [--scope project|global] [--project PATH] [--init-workspace]"
      exit 0
      ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
done

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ADAPTERS_DIR="$REPO_ROOT/adapters"

if [[ ! -d "$ADAPTERS_DIR" ]]; then
  python3 "$REPO_ROOT/scripts/sync.py"
fi

install_antigravity() {
  local src="$ADAPTERS_DIR/antigravity"
  local dest
  if [[ "$SCOPE" == "global" ]]; then
    dest="$HOME/.gemini/config/plugins/agent-company"
  else
    dest="$PROJECT_PATH/.agents/plugins/agent-company"
  fi
  mkdir -p "$dest"
  cp -R "$src/." "$dest/"
  echo "[Antigravity] Installed ($SCOPE) -> $dest"
}

install_claude() {
  local src="$ADAPTERS_DIR/claude"
  if [[ "$SCOPE" == "global" ]]; then
    mkdir -p "$HOME/.claude"
    cp -R "$src/.claude/." "$HOME/.claude/"
    echo "[Claude Code] Installed global agents & skills -> $HOME/.claude"
  else
    mkdir -p "$PROJECT_PATH/.claude" "$PROJECT_PATH/.claude-plugin"
    cp -R "$src/.claude/." "$PROJECT_PATH/.claude/"
    cp -R "$src/.claude-plugin/." "$PROJECT_PATH/.claude-plugin/"
    if [[ ! -f "$PROJECT_PATH/CLAUDE.md" ]]; then
      cp "$src/CLAUDE.md" "$PROJECT_PATH/CLAUDE.md"
    else
      echo "[Claude Code] Kept existing CLAUDE.md"
    fi
    echo "[Claude Code] Installed project config -> $PROJECT_PATH"
  fi
}

install_codex() {
  local src="$ADAPTERS_DIR/codex"
  if [[ "$SCOPE" == "global" ]]; then
    mkdir -p "$HOME/.codex/agents" "$HOME/.agents/skills"
    cp -R "$src/.codex/agents/." "$HOME/.codex/agents/"
    cp -R "$src/.agents/skills/." "$HOME/.agents/skills/"
    if [[ ! -f "$HOME/.codex/config.toml" ]]; then
      cp "$src/.codex/config.toml" "$HOME/.codex/config.toml"
    else
      echo "[Codex CLI] Kept existing ~/.codex/config.toml (ensure multi_agent = true)"
    fi
    echo "[Codex CLI] Installed global agents & skills -> $HOME/.codex"
  else
    mkdir -p "$PROJECT_PATH/.codex/agents" "$PROJECT_PATH/.agents/skills"
    cp -R "$src/.codex/agents/." "$PROJECT_PATH/.codex/agents/"
    cp -R "$src/.agents/skills/." "$PROJECT_PATH/.agents/skills/"
    [[ ! -f "$PROJECT_PATH/.codex/config.toml" ]] && cp "$src/.codex/config.toml" "$PROJECT_PATH/.codex/config.toml"
    if [[ ! -f "$PROJECT_PATH/AGENTS.md" ]]; then
      cp "$src/AGENTS.md" "$PROJECT_PATH/AGENTS.md"
    else
      echo "[Codex CLI] Kept existing AGENTS.md"
    fi
    echo "[Codex CLI] Installed project config -> $PROJECT_PATH"
  fi
}

case "$TARGET" in
  all) install_antigravity; install_claude; install_codex ;;
  antigravity) install_antigravity ;;
  claude) install_claude ;;
  codex) install_codex ;;
  *) echo "Invalid target: $TARGET" >&2; exit 1 ;;
esac

if [[ "$INIT_WORKSPACE" == true ]]; then
  if [[ ! -d "$PROJECT_PATH/.company" ]]; then
    mkdir -p "$PROJECT_PATH/.company"
    cp -R "$REPO_ROOT/templates/company-workspace/." "$PROJECT_PATH/.company/"
    echo "[Workspace] Initialized .company/ -> $PROJECT_PATH/.company"
  else
    echo "[Workspace] .company/ already exists"
  fi
fi
