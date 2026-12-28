#!/bin/bash
set -eu
python=python3
if ! command -v python3 >/dev/null || [ -n "${VIRTUAL_ENV:-}" ]; then
    python=python
fi
exec "$python" -B "$(dirname "$0")/build.py" "$@"
