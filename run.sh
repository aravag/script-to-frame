#!/usr/bin/env sh
# Start Explainer Studio on http://127.0.0.1:8765 and open the browser. Ctrl+C to stop.
cd "$(dirname "$0")" || exit 1
# Windows venvs keep python in Scripts/, macOS/Linux in bin/.
if [ -x .venv/Scripts/python.exe ]; then PY=.venv/Scripts/python.exe
elif [ -x .venv/bin/python ]; then PY=.venv/bin/python
else echo "No .venv found. See README.md, 'Explainer Studio', for setup."; exit 1
fi
exec "$PY" -m studio
