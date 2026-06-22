#!/bin/bash
cd "$(dirname "$0")"
pkill -f "uvicorn main:app" 2>/dev/null; sleep 1
nohup python3 -m uvicorn main:app --host 127.0.0.1 --port 8000 > /tmp/chesscoach_app.log 2>&1 &
sleep 3
echo "App 已重啟 → http://localhost:8000"
curl -fsS http://127.0.0.1:8000/api/play/status 2>/dev/null; echo
