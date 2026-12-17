#!/bin/bash
# navigate to backend directory and start the backend server
cd backend
source .venv/bin/activate
uv run app/main.py & BACKEND_PID=$!

# navigate to frontend directory and start the frontend server
cd ../frontend
npm run dev & FRONTEND_PID=$!

wait $BACKEND_PID
wait $FRONTEND_PID
