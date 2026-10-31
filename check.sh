#!/usr/bin/env bash
# Part of the APK.audio project — http://APK.audio — made by Anthony Kuzub
# MIT Licence. Free, for everyone, for ever. Full text in LICENSE at the root.
#
# The suite, as one command (conftest.py explains the split):
#
#   spice-io        blocking   pure Python: round trips, parser, DXF, limits
#   spice-kicad     advisory   needs kicad-cli on PATH (or $KICAD_CLI)
#   spice-ngspice   advisory   needs ngspice on PATH
#
#   ./check.sh            blocking lane must pass; advisory lanes run when their
#                         binary is present and report, but do not fail the run
#   ./check.sh --strict   advisory lanes fail the run too
#
# Needs python3 with pytest. Run before pushing; nothing runs it for you.
set -u
cd "$(dirname "$0")"
strict=0
[ "${1:-}" = "--strict" ] && strict=1

python3 -m pytest -q -m "not needs_kicad and not needs_ngspice" || { echo "check.sh: spice-io (blocking) FAILED"; exit 1; }
echo "check.sh: spice-io (blocking) passed"

status=0
lane() {
  local name=$1 mark=$2 binary=$3
  if ! command -v "$binary" >/dev/null 2>&1; then
    echo "check.sh: $name (advisory) skipped — $binary not on PATH"
    return
  fi
  # exit 5 is "no tests collected", which is not a failure
  python3 -m pytest -q -m "$mark"; local rc=$?
  if [ $rc -eq 0 ] || [ $rc -eq 5 ]; then
    echo "check.sh: $name (advisory) passed"
  else
    echo "check.sh: $name (advisory) FAILED"
    [ $strict -eq 1 ] && status=1
  fi
}
lane spice-kicad needs_kicad "${KICAD_CLI:-kicad-cli}"
lane spice-ngspice needs_ngspice ngspice
exit $status
