#!/bin/bash
# Start backend server with visible logging

cd "$( dirname "${BASH_SOURCE[0]}" )"

# Kill existing server if running
pkill -f "server.py" 2>/dev/null || true
sleep 1

# Kill processes on port 8080
lsof -ti :8080 2>/dev/null | xargs kill -9 2>/dev/null || true
sleep 1

# Start server with unbuffered output for visible logs
echo "Starting backend server on http://localhost:8080"
echo "Logs will appear below. Press Ctrl+C to stop."
echo "----------------------------------------"
python3 -u server.py --kill 8080

