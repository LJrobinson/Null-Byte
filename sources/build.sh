#!/bin/bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$0")"
export SOURCE_DATE_EPOCH=1798329600
mkdir -p ../fonts/ttf/nullbyte
python3 generate.py
python3 -m fontmake -u NullByte-Regular.ufo -o ttf --keep-direction --keep-overlaps --no-autohint --no-production-names --output-path ../fonts/ttf/nullbyte/NullByte-Regular.ttf
python3 finish.py
python3 validate.py "$@"
