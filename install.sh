#!/usr/bin/env bash
set -euo pipefail

TARGET="all"
SCOPE="project"
PROFILE="full"
PACKS=""
MCP_PRESETS=""
PROJECT_PATH="$(pwd)"
WITH_HOOKS=false
INIT_WORKSPACE=false

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) TARGET="$2"; shift 2 ;;
    --scope) SCOPE="$2"; shift 2 ;;
    --profile) PROFILE="$2"; shift 2 ;;
    --packs) PACKS="$2"; shift 2 ;;
    --mcp) MCP_PRESETS="$2"; shift 2 ;;
    --project) PROJECT_PATH="$2"; shift 2 ;;
    --with-hooks) WITH_HOOKS=true; shift ;;
    --init-workspace) INIT_WORKSPACE=true; shift ;;
    -h|--help)
      echo "Usage: ./install.sh [--target all|antigravity|claude|codex] [--scope project|global] [--profile full|startup|enterprise|rescue] [--packs ai-ml,mobile,3d-creative] [--mcp github,postgres,playwright,context7] [--project PATH] [--with-hooks] [--init-workspace]"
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

copy_filtered_agents() {
  local src_dir="$1" dest_dir="$2" ext="$3"
  mkdir -p "$dest_dir"
  python3 - "$REPO_ROOT/core/profiles.json" "$PROFILE" "$src_dir" "$dest_dir" "$ext" <<'PY'
import json, shutil, sys
from pathlib import Path

profiles = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
allowed = profiles[sys.argv[2]]["agents"]
src, dest, ext = Path(sys.argv[3]), Path(sys.argv[4]), sys.argv[5]
for f in src.glob(f"*{ext}"):
    if allowed == "*" or f.stem in allowed:
        shutil.copy2(f, dest / f.name)
PY
}

IFS=',' read -ra PACK_LIST <<< "$PACKS"

install_antigravity() {
  local src="$ADAPTERS_DIR/antigravity"
  local dest
  if [[ "$SCOPE" == "global" ]]; then
    dest="$HOME/.gemini/config/plugins/agent-company"
  else
    dest="$PROJECT_PATH/.agents/plugins/agent-company"
  fi
  mkdir -p "$dest"
  cp "$src/plugin.json" "$dest/plugin.json"
  cp -R "$src/rules" "$dest/"
  cp -R "$src/skills" "$dest/"
  [[ -d "$src/assets" ]] && cp -R "$src/assets" "$dest/"
  copy_filtered_agents "$src/agents" "$dest/agents" ".md"
  if [[ "$WITH_HOOKS" == true && -f "$src/hooks.json" ]]; then
    cp "$src/hooks.json" "$dest/hooks.json"
    cp -R "$src/hooks" "$dest/"
  fi
  for pack in "${PACK_LIST[@]}"; do
    [[ -z "$pack" ]] && continue
    local pdir="$ADAPTERS_DIR/packs/$pack/antigravity"
    [[ -d "$pdir/agents" ]] && cp -R "$pdir/agents/." "$dest/agents/"
    [[ -d "$pdir/skills" ]] && cp -R "$pdir/skills/." "$dest/skills/"
  done
  echo "[Antigravity] Installed ($SCOPE, profile=$PROFILE) -> $dest"
}

install_claude() {
  local src="$ADAPTERS_DIR/claude"
  local claude_base
  claude_base=$([[ "$SCOPE" == "global" ]] && echo "$HOME/.claude" || echo "$PROJECT_PATH/.claude")
  mkdir -p "$claude_base/skills"
  copy_filtered_agents "$src/.claude/agents" "$claude_base/agents" ".md"
  cp -R "$src/.claude/skills/." "$claude_base/skills/"
  if [[ "$WITH_HOOKS" == true && "$SCOPE" == "project" ]]; then
    mkdir -p "$claude_base/hooks"
    cp -R "$src/.claude/hooks/." "$claude_base/hooks/"
    [[ ! -f "$claude_base/settings.json" ]] && cp "$src/.claude/settings.json" "$claude_base/settings.json"
  fi
  if [[ "$SCOPE" == "project" ]]; then
    mkdir -p "$PROJECT_PATH/.claude-plugin"
    cp -R "$src/.claude-plugin/." "$PROJECT_PATH/.claude-plugin/"
    [[ ! -f "$PROJECT_PATH/CLAUDE.md" ]] && cp "$src/CLAUDE.md" "$PROJECT_PATH/CLAUDE.md"
  fi
  for pack in "${PACK_LIST[@]}"; do
    [[ -z "$pack" ]] && continue
    local pdir="$ADAPTERS_DIR/packs/$pack/claude/.claude"
    [[ -d "$pdir/agents" ]] && cp -R "$pdir/agents/." "$claude_base/agents/"
    [[ -d "$pdir/skills" ]] && cp -R "$pdir/skills/." "$claude_base/skills/"
  done
  echo "[Claude Code] Installed ($SCOPE, profile=$PROFILE) -> $claude_base"
}

install_codex() {
  local src="$ADAPTERS_DIR/codex"
  local codex_base skills_dest
  if [[ "$SCOPE" == "global" ]]; then
    codex_base="$HOME/.codex"
    skills_dest="$HOME/.agents/skills"
  else
    codex_base="$PROJECT_PATH/.codex"
    skills_dest="$PROJECT_PATH/.agents/skills"
  fi
  mkdir -p "$codex_base/agents" "$skills_dest"
  copy_filtered_agents "$src/.codex/agents" "$codex_base/agents" ".toml"
  cp -R "$src/.agents/skills/." "$skills_dest/"
  [[ ! -f "$codex_base/config.toml" ]] && cp "$src/.codex/config.toml" "$codex_base/config.toml"
  if [[ "$SCOPE" == "project" && ! -f "$PROJECT_PATH/AGENTS.md" ]]; then
    cp "$src/AGENTS.md" "$PROJECT_PATH/AGENTS.md"
  fi
  for pack in "${PACK_LIST[@]}"; do
    [[ -z "$pack" ]] && continue
    local pdir="$ADAPTERS_DIR/packs/$pack/codex"
    [[ -d "$pdir/.codex/agents" ]] && cp -R "$pdir/.codex/agents/." "$codex_base/agents/"
    [[ -d "$pdir/.agents/skills" ]] && cp -R "$pdir/.agents/skills/." "$skills_dest/"
  done
  echo "[Codex CLI] Installed ($SCOPE, profile=$PROFILE) -> $codex_base"
}

case "$TARGET" in
  all) install_antigravity; install_claude; install_codex ;;
  antigravity) install_antigravity ;;
  claude) install_claude ;;
  codex) install_codex ;;
  *) echo "Invalid target: $TARGET" >&2; exit 1 ;;
esac

if [[ -n "$MCP_PRESETS" && "$SCOPE" == "project" && ! -f "$PROJECT_PATH/.mcp.json" ]]; then
  python3 - "$REPO_ROOT/presets/mcp" "$MCP_PRESETS" "$PROJECT_PATH/.mcp.json" <<'PY'
import json, sys
from pathlib import Path

presets_dir, names, out = Path(sys.argv[1]), [n.strip() for n in sys.argv[2].split(",") if n.strip()], Path(sys.argv[3])
merged = {"mcpServers": {}}
for name in names:
    data = json.loads((presets_dir / f"{name}.json").read_text(encoding="utf-8"))
    merged["mcpServers"].update(data.get("mcpServers", {}))
out.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
print(f"[MCP] Wrote presets ({', '.join(names)}) -> {out}")
PY
fi

if [[ "$INIT_WORKSPACE" == true ]]; then
  python3 "$REPO_ROOT/scripts/company.py" init --project "$PROJECT_PATH"
fi
