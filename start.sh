#!/usr/bin/env bash
# helper script to start backend and frontend servers for the music bot
# usage: ./start.sh  (you may need to chmod +x start.sh first)

# backend
cd "$(dirname "$0")/backend" || exit 1
if [ ! -d venv ]; then
    echo "creating virtualenv..."
    python3 -m venv venv
fi
source venv/bin/activate
pip install -r requirements.txt
# run flask app in background so we can start frontend
python3 app.py &
BACKEND_PID=$!

echo "Flask backend running on http://127.0.0.1:5000 (pid $BACKEND_PID)"

echo "starting frontend server..."
cd "$(dirname "$0")/frontend" || exit 1
if command -v npm >/dev/null 2>&1 && [ -f package.json ]; then
    echo "npm detected; launching React development server"
    npm run dev &
    FRONTEND_CMD="npm run dev"
else
    echo "npm not found or no package.json, serving static files"
    python3 -m http.server 8000 &
    FRONTEND_CMD="python3 -m http.server 8000"
fi

if command -v open >/dev/null 2>&1; then
    echo "opening http://localhost:8000 in your browser..."
    open "http://localhost:8000"
fi

echo "frontend launched with: $FRONTEND_CMD"

echo "to stop backend: kill $BACKEND_PID"