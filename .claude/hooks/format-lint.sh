#!/usr/bin/env bash
# format-lint.sh: Claude Code PostToolUse hook for Edit|Write.
# Formats and lints only the file that was just changed.
#   exit 0 = clean, skipped, or a tool/config is missing (a note is printed)
#   exit 2 = lint errors remain; they are printed so the agent fixes them
# No -e: we read each tool's exit code ourselves.
set -uo pipefail

note() { printf 'format-lint: %s\n' "$1" >&2; }

# --- Read the changed file's path (jq, else python3) -------------------------
INPUT=$(cat)
if command -v jq >/dev/null 2>&1; then
  FILE=$(printf '%s' "$INPUT" | jq -r '.tool_input.file_path // empty' 2>/dev/null) || FILE=""
elif command -v python3 >/dev/null 2>&1; then
  FILE=$(printf '%s' "$INPUT" | python3 -c 'import json,sys; print((json.load(sys.stdin).get("tool_input") or {}).get("file_path") or "")' 2>/dev/null) || FILE=""
else
  note "jq or python3 is needed to read the hook input; skipped."; exit 0
fi
if [ -z "$FILE" ] || [ ! -f "$FILE" ]; then exit 0; fi

ROOT=${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel 2>/dev/null || pwd)}
case $FILE in /*) ;; *) FILE="$PWD/$FILE" ;; esac
REL=${FILE#"$ROOT"/}

# --- Skip protected areas and generated files --------------------------------
case $REL in
  /*) exit 0 ;;                                                    # outside the repo
  backend/alembic/versions/*|backend/app/models/*|backend/app/api/*) note "protected area, not touched: $REL"; exit 0 ;;
  frontend/app/api/*) note "generated API client, not touched: $REL"; exit 0 ;;
  .claude/*|.codex/*|.githooks/*|.github/workflows/*|docker-compose.yml) exit 0 ;;
  .env*|*/.env*) exit 0 ;;
  */node_modules/*|*/.venv/*|frontend/build/*|frontend/.react-router/*|*/dist/*) exit 0 ;;
esac

# --- Backend: Python ---------------------------------------------------------
format_python() {
  local sub=${REL#backend/} out
  command -v uv >/dev/null 2>&1 || { note "uv not installed; skipped $REL"; return 0; }
  [ -f "$ROOT/backend/pyproject.toml" ] || { note "backend/pyproject.toml missing; skipped $REL"; return 0; }
  cd "$ROOT/backend" || return 0
  # --no-sync: never install or update packages from a hook
  uv run --no-sync ruff --version >/dev/null 2>&1 || { note "ruff not installed in backend env (run: cd backend && uv sync); skipped"; return 0; }
  if ! out=$(uv run --no-sync ruff format "$sub" 2>&1); then
    printf 'ruff format failed on %s:\n%s\n' "$REL" "$out" >&2; return 2
  fi
  if ! out=$(uv run --no-sync ruff check --fix "$sub" 2>&1); then
    printf 'ruff found problems it could not fix in %s:\n%s\n' "$REL" "$out" >&2; return 2
  fi
  return 0
}

# --- Frontend: TypeScript, JS, CSS, JSON, Markdown ---------------------------
has_prettier_config() {
  local f
  for f in .prettierrc .prettierrc.json .prettierrc.yaml .prettierrc.yml .prettierrc.json5 .prettierrc.toml \
           .prettierrc.js .prettierrc.cjs .prettierrc.mjs .prettierrc.ts .prettierrc.cts .prettierrc.mts \
           prettier.config.js prettier.config.cjs prettier.config.mjs prettier.config.ts prettier.config.cts prettier.config.mts; do
    [ -f "$f" ] && return 0
  done
  if command -v jq >/dev/null 2>&1; then jq -e 'has("prettier")' package.json >/dev/null 2>&1 && return 0; fi
  return 1
}
has_eslint_config() {
  local f
  for f in eslint.config.js eslint.config.mjs eslint.config.cjs eslint.config.ts eslint.config.mts eslint.config.cts; do
    [ -f "$f" ] && return 0
  done
  return 1
}
format_frontend() {
  local sub=${REL#frontend/} out rc
  command -v pnpm >/dev/null 2>&1 || { note "pnpm not installed; skipped $REL"; return 0; }
  cd "$ROOT/frontend" || return 0
  [ -f package.json ] || { note "frontend/package.json missing; skipped $REL"; return 0; }
  # pnpm exec only runs installed binaries; it never downloads (npx is denied)
  if [ ! -x node_modules/.bin/prettier ]; then note "prettier not installed (run: cd frontend && pnpm install); skipped"
  elif ! has_prettier_config; then note "no Prettier config in frontend/; skipped formatting"
  elif ! out=$(pnpm exec prettier --write --log-level warn "$sub" 2>&1); then
    printf 'prettier failed on %s:\n%s\n' "$REL" "$out" >&2; return 2
  fi
  case $sub in *.ts|*.tsx|*.js|*.jsx) ;; *) return 0 ;; esac
  if [ ! -x node_modules/.bin/eslint ]; then note "eslint not installed; skipped lint"; return 0; fi
  if ! has_eslint_config; then note "no eslint.config.* in frontend/; skipped lint"; return 0; fi
  out=$(pnpm exec eslint --fix "$sub" 2>&1); rc=$?
  if [ $rc -eq 1 ]; then printf 'eslint found problems it could not fix in %s:\n%s\n' "$REL" "$out" >&2; return 2; fi
  if [ $rc -ne 0 ]; then note "eslint could not run (exit $rc); skipped: ${out%%$'\n'*}"; fi
  return 0
}

rc=0
case $REL in
  backend/*.py) format_python; rc=$? ;;
  frontend/*.ts|frontend/*.tsx|frontend/*.js|frontend/*.jsx|frontend/*.css|frontend/*.json|frontend/*.md) format_frontend; rc=$? ;;
esac
exit $rc
