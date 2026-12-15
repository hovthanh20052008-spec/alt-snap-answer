#!/usr/bin/env bash
# Alt Snap Answer on Linux (X11 recommended; Wayland may block global
# hotkeys/screenshots - see README). Usage: ./run.sh
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install -q -r requirements.txt
exec .venv/bin/python alt_snap_answer.py
