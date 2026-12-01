#!/usr/bin/env sh
# Start the map app + API (macOS / Linux):  sh start.sh
cd "$(dirname "$0")" || exit 1
PY=$(command -v python3 || command -v python)
[ -z "$PY" ] && { echo "Python 3.9+ not found"; exit 1; }
"$PY" -c "import numpy" 2>/dev/null || "$PY" -m pip install -r requirements.txt
PORT=${PORT:-8000}
URL="http://127.0.0.1:$PORT/app.html"
echo "Opening $URL  (Ctrl+C stops the server)"
( sleep 2; (command -v open >/dev/null && open "$URL") || (command -v xdg-open >/dev/null && xdg-open "$URL") ) >/dev/null 2>&1 &
PYTHONIOENCODING=utf-8 PORT=$PORT "$PY" server/app.py
