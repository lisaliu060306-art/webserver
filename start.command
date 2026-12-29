#!/bin/bash
# Double-click this file on a Mac to start the game
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv/bin/python ]; then
    echo "Setting up for the first time..."
    python3 -m venv .venv || exit 1
fi
.venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt || exit 1
exec .venv/bin/python server.py
