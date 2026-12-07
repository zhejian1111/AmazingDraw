#!/usr/bin/env bash
# Dist shim: run compiled check_prompt_body from card_engine_core/native.
# 兼容 Windows：优先 python3（3.12+），回退 py -3.12 / python（需 >= 3.12）。
set -euo pipefail

_here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
_native=""
_dir="$_here"
while [ -n "$_dir" ] && [ "$_dir" != "/" ]; do
  if [ -d "$_dir/card_engine_core/native" ]; then
    _native="$_dir/card_engine_core/native"
    break
  fi
  _dir="$(dirname "$_dir")"
done
if [ -z "$_native" ]; then
  echo "card_engine_core/native not found" >&2
  exit 1
fi

export PYTHONPATH="${_native}${PYTHONPATH:+:$PYTHONPATH}"
export CHECK_PROMPT_SCRIPT_DIR="$_here"

_py_ok() {
  "$@" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' >/dev/null 2>&1
}

_PY=""
for cand in "python3" "python"; do
  if command -v "$cand" >/dev/null 2>&1 && _py_ok "$cand"; then
    _PY="$cand"
    break
  fi
done
if [ -z "$_PY" ] && command -v py >/dev/null 2>&1 && _py_ok py -3.12; then
  exec py -3.12 - "$_native" "$@" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from check_prompt_body import run_embedded
raise SystemExit(run_embedded("single", sys.argv[2:]))
PY
fi
if [ -z "$_PY" ]; then
  echo "[check] 未找到 Python 3.12+（python3 / py -3.12），跳过深度校验：提示词已由 render 产出，可自行复核。" >&2
  exit 2
fi

exec "$_PY" - "$_native" "$@" <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from check_prompt_body import run_embedded
raise SystemExit(run_embedded("single", sys.argv[2:]))
PY