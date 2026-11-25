#!/usr/bin/env bash
# guard-bash.sh: Claude Code PreToolUse hook for the Bash tool.
# Reads the hook JSON on stdin and checks every part of the command.
#   exit 0 = no rule matched (the normal permission rules in settings.json still apply)
#   exit 2 = blocked; the one-line reason on stderr is shown to the agent
#
# ---------------------------------------------------------------------------
# RULES: every rule lives in this block. Review and change them here.
#   R1  Package managers other than pnpm / uv
#   R2  Network downloads (curl, wget) and piping anything into a shell
#   R3  rm with a recursive flag in any form (-r, -R, -rf, -fr, -r -f, --recursive), with or without force
#   R4  git: force push (-f, --force, --force-with-lease, +refspec), push whose
#       destination is main, bare push while on main, push --all/--mirror,
#       reset --hard, clean -f, branch -D, --no-verify (and commit -n)
#   R5  Database: alembic downgrade, dropdb, SQL DROP/TRUNCATE,
#       docker compose down -v, docker volume rm/prune, docker system prune
#   R6  Secrets: .env files (except .env.example), *.pem, *.key, secrets/,
#       ~/.ssh, ~/.aws, printenv, bare env
# Before checking, these wrappers are unwrapped: VAR=x, sudo, env, command, exec,
# nohup, time, nice, timeout, xargs, eval, uv run, pnpm exec, bash/sh/zsh -c, find -exec.
# ---------------------------------------------------------------------------
PROTECTED_BRANCH="main"
DENY_PKG_MANAGERS="npm npx yarn bun bunx pip pip3 poetry pipenv conda"           # R1
DENY_NETWORK="curl wget"                                                          # R2
PIPE_TO_SHELL_RE='\|[[:space:]]*(sudo[[:space:]]+)?(bash|sh|zsh|dash|ksh)([[:space:]]|$)'  # R2
SQL_DESTRUCTIVE_RE='(^|[^a-z0-9_])(drop[[:space:]]+(table|database|schema|index|view|sequence|type|role|user|owned|extension|function|materialized)|truncate)([^a-z0-9_]|$)'  # R5
SECRET_ALLOWED_FILE=".env.example"                                                # R6
SHELLS="bash sh zsh dash ksh"
# Heredoc bodies fed to these programs are checked as commands; other heredoc
# bodies (for example a commit message via cat <<EOF) are skipped.
HEREDOC_RUNNERS="bash sh zsh dash ksh eval psql mysql sqlite3 python python3 node"
# ---------------------------------------------------------------------------

set -o pipefail
set -f            # no filename globbing while we split words
export LC_ALL=C   # byte-wise string handling (faster, same on macOS and Linux)

block() { printf 'Blocked: %s\n' "$1" >&2; exit 2; }
has_word() { case " $1 " in *" $2 "*) return 0 ;; esac; return 1; }

# --- Read the hook input (jq, else python3, else fail closed) --------------
INPUT=$(cat)
if command -v jq >/dev/null 2>&1; then
  CMD=$(printf '%s' "$INPUT" | jq -r '.tool_input.command // empty' 2>/dev/null) || block "could not parse the hook input as JSON."
  HOOK_CWD=$(printf '%s' "$INPUT" | jq -r '.cwd // empty' 2>/dev/null) || HOOK_CWD=""
elif command -v python3 >/dev/null 2>&1; then
  CMD=$(printf '%s' "$INPUT" | python3 -c 'import json,sys; d=json.load(sys.stdin); print((d.get("tool_input") or {}).get("command") or "")' 2>/dev/null) || block "could not parse the hook input as JSON."
  HOOK_CWD=$(printf '%s' "$INPUT" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("cwd") or "")' 2>/dev/null) || HOOK_CWD=""
else
  block "guard-bash.sh needs jq or python3 to read the command; install one of them."
fi
if [ -z "$CMD" ]; then exit 0; fi
WORKDIR=${HOOK_CWD:-${CLAUDE_PROJECT_DIR:-$PWD}}

# From here on, any unexpected error blocks the command (fail closed).
# -u is left out on purpose: bash 3.2 (macOS) treats empty arrays as unbound.
set -Eeo pipefail
trap 'echo "Blocked: guard-bash.sh failed unexpectedly (line $LINENO); ask the user to check the hook." >&2; exit 2' ERR

current_branch() { git -C "$1" symbolic-ref --quiet --short HEAD 2>/dev/null || true; }

# --- Drop heredoc bodies that are plain data (e.g. commit messages) ---------
line_has_runner() {
  local s=$1 w
  s=${s//[;&|()\`\"\'\$<>]/ }
  for w in $s; do
    if has_word "$HEREDOC_RUNNERS" "${w##*/}"; then return 0; fi
  done
  return 1
}
strip_heredocs() {
  local line l2 delim="" dash="" keep=0
  local re="<<(-?)[[:space:]]*[\"']?([A-Za-z_][A-Za-z0-9_]*)"
  STRIPPED=""
  while IFS= read -r line || [ -n "$line" ]; do
    if [ -n "$delim" ]; then
      l2=$line
      if [ "$dash" = "-" ]; then while [ "${l2:0:1}" = $'\t' ]; do l2=${l2:1}; done; fi
      if [ "$l2" = "$delim" ]; then delim=""; continue; fi
      if [ $keep -eq 1 ]; then STRIPPED+="$line"$'\n'; fi
      continue
    fi
    STRIPPED+="$line"$'\n'
    l2=${line//<<</ }
    if [[ $l2 =~ $re ]]; then
      dash=${BASH_REMATCH[1]}; delim=${BASH_REMATCH[2]}; keep=0
      if line_has_runner "$line"; then keep=1; fi
    fi
  done <<< "$1"
  return 0
}

# --- Split into commands and words -------------------------------------------
# Separators: newline ; && || | |& & ( ) ` $(
# Quotes are dropped, so quoted text is checked like plain words (fail safe).
SEP=$'\x1f'
tokenize() {
  local s=$1 n=${#1} i=0 c nx pv tok="" seg=""
  SEGS=()
  while [ $i -lt $n ]; do
    c=${s:i:1}; nx=${s:i+1:1}; pv=""
    if [ $i -gt 0 ]; then pv=${s:i-1:1}; fi
    case $c in
      "'"|'"') ;;
      '\') if [ "$nx" != $'\n' ]; then tok+=$nx; fi; i=$((i+1)) ;;
      ' '|$'\t') if [ -n "$tok" ]; then seg+="$tok$SEP"; tok=""; fi ;;
      $'\n'|';'|'('|')'|'`'|'|'|'&')
        if [ "$c" = '&' ] && [ "$nx" != '&' ] && { [ "$pv" = '>' ] || [ "$pv" = '<' ] || [ "$nx" = '>' ]; }; then
          tok+=$c   # redirection such as 2>&1 or &>file, not a separator
        else
          if [ -n "$tok" ]; then seg+="$tok$SEP"; tok=""; fi
          if [ -n "$seg" ]; then SEGS+=("$seg"); seg=""; fi
          if [ "$c" = '|' ] || [ "$c" = '&' ]; then
            if [ "$nx" = '|' ] || [ "$nx" = '&' ]; then i=$((i+1)); fi
          fi
        fi ;;
      '$') if [ "$nx" = '(' ]; then
             if [ -n "$tok" ]; then seg+="$tok$SEP"; tok=""; fi
             if [ -n "$seg" ]; then SEGS+=("$seg"); seg=""; fi
             i=$((i+1))
           else tok+=$c; fi ;;
      *) tok+=$c ;;
    esac
    i=$((i+1))
  done
  if [ -n "$tok" ]; then seg+="$tok$SEP"; fi
  if [ -n "$seg" ]; then SEGS+=("$seg"); fi
  return 0
}

# --- Helpers on the current command's words (array T) -----------------------
shift_T() {
  local k=${1:-1}
  if [ ${#T[@]} -le "$k" ]; then T=(); else T=("${T[@]:$k}"); fi
  return 0
}
first_is_option() { [ ${#T[@]} -gt 0 ] && [ "${T[0]:0:1}" = "-" ]; }

# R6: any word that names a secret file or folder
check_secret_word() {
  local t=$1 piece base
  while [ -n "$t" ] && case ${t:0:1} in [0-9\<\>\&]) true ;; *) false ;; esac; do t=${t:1}; done
  for piece in ${t//[=:,]/ }; do
    base=${piece##*/}
    case $base in
      "$SECRET_ALLOWED_FILE") ;;
      .env*) block "commands that touch .env files are not allowed (secrets); .env.example is fine." ;;
      ?*.[pP][eE][mM]|?*.[kK][eE][yY]) block "key and certificate files (*.pem, *.key) are off limits." ;;
    esac
    case "/$piece/" in
      */secrets/*) block "the secrets/ folder is off limits." ;;
      */.ssh/*|*/.aws/*) block "~/.ssh and ~/.aws are off limits." ;;
    esac
  done
  return 0
}

# Remove wrappers so the real command is checked (sudo npm i -> npm i)
unwrap() {
  local w b i found sub
  while [ ${#T[@]} -gt 0 ]; do
    w=${T[0]}; b=${w##*/}
    if [[ $w =~ ^[A-Za-z_][A-Za-z0-9_]*= ]]; then shift_T; continue; fi   # VAR=x cmd
    case $b in
      sudo|doas)
        shift_T
        while first_is_option; do
          case ${T[0]} in -u|-g|-h|-p|-C|-U|-r|-t|-D) shift_T 2 ;; --) shift_T; break ;; *) shift_T ;; esac
        done ;;
      env)
        shift_T
        while [ ${#T[@]} -gt 0 ]; do
          case ${T[0]} in -u|--unset|-C|--chdir) shift_T 2 ;; -*|*=*) shift_T ;; *) break ;; esac
        done
        if [ ${#T[@]} -eq 0 ]; then block "printing environment variables (env) can expose secrets."; fi ;;
      command)
        if [ "${T[1]:-}" = "-v" ] || [ "${T[1]:-}" = "-V" ]; then T=(); return 0; fi   # lookup only
        shift_T ;;
      builtin|exec|nohup|time|eval)
        shift_T
        while first_is_option; do shift_T; done ;;
      nice)
        shift_T
        if [ "${T[0]:-}" = "-n" ]; then shift_T 2; fi
        while first_is_option; do shift_T; done ;;
      timeout)
        shift_T
        while first_is_option; do case ${T[0]} in -s|-k|--signal|--kill-after) shift_T 2 ;; *) shift_T ;; esac; done
        shift_T ;;   # the duration
      xargs)
        shift_T
        while first_is_option; do case ${T[0]} in -I|-n|-P|-L|-s|-d|-E|-a) shift_T 2 ;; *) shift_T ;; esac; done ;;
      uv)
        i=1
        while [ $i -lt ${#T[@]} ] && [ "${T[$i]:0:1}" = "-" ]; do
          case ${T[$i]} in --directory|--project|--cache-dir|--config-file|--python|-p) i=$((i+2)) ;; *) i=$((i+1)) ;; esac
        done
        if [ "${T[$i]:-}" != "run" ]; then return 0; fi
        shift_T $((i+1))
        while first_is_option; do
          case ${T[0]} in
            --with|--with-editable|--with-requirements|--directory|--project|--python|-p|--env-file|--package|--group|--extra|--index|--default-index) shift_T 2 ;;
            --) shift_T; break ;;
            *) shift_T ;;
          esac
        done ;;
      pnpm)
        i=1
        while [ $i -lt ${#T[@]} ] && [ "${T[$i]:0:1}" = "-" ]; do
          case ${T[$i]} in --dir|-C|--filter|-F|--workspace-dir) i=$((i+2)) ;; *) i=$((i+1)) ;; esac
        done
        if [ "${T[$i]:-}" != "exec" ]; then return 0; fi
        shift_T $((i+1)) ;;
      bash|sh|zsh|dash|ksh)
        i=1; found=0
        while [ $i -lt ${#T[@]} ] && { [ "${T[$i]:0:1}" = "-" ] || [ "${T[$i]:0:1}" = "+" ]; }; do
          case ${T[$i]} in
            -o|+o|-O|+O) i=$((i+2)) ;;
            --*) i=$((i+1)) ;;
            -*c*) found=1; i=$((i+1)); break ;;
            *) i=$((i+1)) ;;
          esac
        done
        if [ $found -eq 1 ]; then shift_T $i; else T=(); return 0; fi ;;   # a script file cannot be inspected
      find)
        i=1; found=0
        while [ $i -lt ${#T[@]} ]; do
          case ${T[$i]} in -exec|-execdir|-ok|-okdir) found=1; break ;; esac
          i=$((i+1))
        done
        if [ $found -eq 1 ]; then shift_T $((i+1)); else T=(); return 0; fi ;;
      *) return 0 ;;
    esac
  done
  return 0
}

# R3: any recursive rm (force flag or not)
check_rm() {
  local t
  for t in "${T[@]:1}"; do
    case $t in
      --) break ;;
      --recursive) block "recursive rm is not allowed; delete specific files or ask the user." ;;
      --*) ;;
      -*[rR]*) block "recursive rm is not allowed; delete specific files or ask the user." ;;
    esac
  done
  return 0
}

# R4 (push part)
check_push() {
  local gdir=$1 t spec dst cur force=0 all=0 skip=0
  local -a pos
  pos=()
  for t in "${ARGS[@]}"; do
    if [ $skip -eq 1 ]; then skip=0; continue; fi
    case $t in
      --force|--force-with-lease|--force-with-lease=*) force=1 ;;
      --mirror|--all|--branches) all=1 ;;
      --repo|--push-option|--receive-pack|--exec) skip=1 ;;
      --*) ;;
      -*) case $t in *f*) force=1 ;; esac
          case $t in *o) skip=1 ;; esac ;;
      *) pos+=("$t") ;;
    esac
  done
  if [ $force -eq 1 ]; then block "force push is not allowed (-f, --force, --force-with-lease)."; fi
  if [ $all -eq 1 ]; then block "push --all / --mirror would include $PROTECTED_BRANCH; push one feature branch."; fi
  if [ ${#pos[@]} -le 1 ]; then
    # bare "git push" or "git push <remote>" pushes the current branch
    cur=$(current_branch "$gdir")
    if [ "$cur" = "$PROTECTED_BRANCH" ]; then
      block "you are on $PROTECTED_BRANCH; a bare git push would push $PROTECTED_BRANCH. Switch to a feature branch."
    fi
    return 0
  fi
  for spec in "${pos[@]:1}"; do
    case $spec in +*) block "force push with a +refspec ($spec) is not allowed." ;; esac
    case $spec in *:*) dst=${spec#*:} ;; *) dst=$spec ;; esac
    dst=${dst#refs/heads/}
    if [ "$dst" = "$PROTECTED_BRANCH" ]; then
      block "pushing to $PROTECTED_BRANCH is not allowed; push a feature branch and open a pull request."
    fi
    if [ "$dst" = "HEAD" ] || [ "$dst" = "@" ]; then
      cur=$(current_branch "$gdir")
      if [ "$cur" = "$PROTECTED_BRANCH" ]; then block "HEAD is $PROTECTED_BRANCH; pushing it is not allowed."; fi
    fi
  done
  return 0
}

# R4
check_git() {
  local i=1 t sub gdir=$WORKDIR
  while [ $i -lt ${#T[@]} ]; do
    case ${T[$i]} in
      -C) gdir=${T[$((i+1))]:-.}
          case $gdir in /*) ;; *) gdir="$WORKDIR/$gdir" ;; esac
          i=$((i+2)) ;;
      -c|--git-dir|--work-tree|--namespace|--config-env) i=$((i+2)) ;;
      -*) i=$((i+1)) ;;
      *) break ;;
    esac
  done
  sub=${T[$i]:-}
  ARGS=("${T[@]:$((i+1))}")
  for t in "${ARGS[@]}"; do
    if [ "$t" = "--no-verify" ]; then block "--no-verify skips the safety hooks."; fi
  done
  case $sub in
    push) check_push "$gdir" ;;
    reset)
      for t in "${ARGS[@]}"; do
        if [ "$t" = "--hard" ]; then block "git reset --hard discards work; ask the user."; fi
      done ;;
    clean)
      for t in "${ARGS[@]}"; do
        case $t in --force) block "git clean -f deletes untracked files; ask the user." ;; --*) ;; -*f*) block "git clean -f deletes untracked files; ask the user." ;; esac
      done ;;
    branch)
      local del=0 frc=0
      for t in "${ARGS[@]}"; do
        case $t in
          --delete) del=1 ;; --force) frc=1 ;; --*) ;;
          -*D*) block "git branch -D force-deletes a branch; ask the user." ;;
          -*) case $t in *d*) del=1 ;; esac; case $t in *f*) frc=1 ;; esac ;;
        esac
      done
      if [ $del -eq 1 ] && [ $frc -eq 1 ]; then block "git branch --delete --force is not allowed; ask the user."; fi ;;
    commit)
      for t in "${ARGS[@]}"; do
        case $t in --*) ;; -*n*) block "git commit -n skips the safety hooks." ;; esac
      done ;;
  esac
  return 0
}

# R5 (docker part)
check_compose_down() {
  local start=$1 i seen=0 t
  i=$start
  while [ $i -lt ${#T[@]} ]; do
    t=${T[$i]}
    if [ $seen -eq 0 ]; then
      if [ "$t" = "down" ]; then seen=1; fi
    else
      case $t in --volumes|-v) block "docker compose down -v deletes the database volume; ask the user." ;; --*) ;; -*v*) block "docker compose down -v deletes the database volume; ask the user." ;; esac
    fi
    i=$((i+1))
  done
  return 0
}
check_docker() {
  local i=1
  while [ $i -lt ${#T[@]} ] && [ "${T[$i]:0:1}" = "-" ]; do
    case ${T[$i]} in --context|-c|--host|-H|--config|--log-level|-l) i=$((i+2)) ;; *) i=$((i+1)) ;; esac
  done
  case ${T[$i]:-} in
    compose) check_compose_down $((i+1)) ;;
    volume) case ${T[$((i+1))]:-} in rm|remove|prune) block "deleting docker volumes is not allowed; ask the user." ;; esac ;;
    system) if [ "${T[$((i+1))]:-}" = "prune" ]; then block "docker system prune is not allowed; ask the user."; fi ;;
  esac
  return 0
}

check_command() {
  local b t
  if [ ${#T[@]} -eq 0 ]; then return 0; fi
  b=${T[0]##*/}
  if has_word "$DENY_PKG_MANAGERS" "$b"; then block "use pnpm (frontend/) or uv (backend/), not $b."; fi
  case $b in
    python|python3|python3.*)
      if [ "${T[1]:-}" = "-m" ]; then
        case ${T[2]:-} in pip|pip3|ensurepip) block "use uv, not python -m pip." ;; esac
      fi ;;
  esac
  if has_word "$DENY_NETWORK" "$b"; then block "network downloads ($b) are not allowed; ask the user."; fi
  case $b in
    rm) check_rm ;;
    git) check_git ;;
    alembic)
      for t in "${T[@]:1}"; do
        if [ "$t" = "downgrade" ]; then block "alembic downgrade can drop data; write a new migration or ask the user."; fi
      done ;;
    dropdb) block "dropdb is not allowed; ask the user." ;;
    docker) check_docker ;;
    docker-compose) check_compose_down 1 ;;
    printenv) block "printenv can expose secrets." ;;
  esac
  return 0
}

# --- Main --------------------------------------------------------------------
strip_heredocs "$CMD"
LOWER=$(printf '%s' "$STRIPPED" | tr '[:upper:]' '[:lower:]')
if [[ $LOWER =~ $SQL_DESTRUCTIVE_RE ]]; then block "SQL DROP/TRUNCATE is not allowed; write an Alembic migration and ask the user."; fi
if [[ $STRIPPED =~ $PIPE_TO_SHELL_RE ]]; then block "piping into a shell is not allowed."; fi

tokenize "$STRIPPED"
for seg in "${SEGS[@]}"; do
  T=()
  IFS=$SEP read -r -a T <<< "$seg"
  for word in "${T[@]}"; do check_secret_word "$word"; done
  unwrap
  check_command
done
exit 0
