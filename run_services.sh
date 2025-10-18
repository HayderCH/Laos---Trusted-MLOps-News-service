#!/bin/bash

echo "Starting Trusted News Service..."
echo

# Activate virtual environment
source .venv/bin/activate
if [ $? -ne 0 ]; then
    echo "Error: Failed to activate virtual environment"
    echo "Please ensure virtual environment exists at .venv"
    exit 1
fi

echo "Virtual environment activated."
echo

# Function to cleanup background processes
cleanup() {
    echo
    echo "Stopping services..."
    kill 0
}

# Set trap to cleanup on script exit
trap cleanup EXIT

# Start FastAPI in background
echo "Starting FastAPI backend on port 8000..."
uvicorn src.serving.app:app --host 0.0.0.0 --port 8000 --reload &
FASTAPI_PID=$!

# Wait a moment for FastAPI to start
sleep 3

# Start Streamlit (this will run in foreground)
echo "Starting Streamlit dashboard on port 8502..."
streamlit run streamlit_app.py

echo
echo "Services stopped."