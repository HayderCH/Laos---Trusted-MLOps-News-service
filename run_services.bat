@echo off
echo Starting Trusted News Service...
echo.

REM Activate virtual environment
call .\.venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo Error: Failed to activate virtual environment
    echo Please ensure virtual environment exists at .venv
    pause
    exit /b 1
)

echo Virtual environment activated.
echo.

REM Start FastAPI in background
echo Starting FastAPI backend on port 8000...
start "FastAPI Backend" cmd /k "uvicorn src.serving.app:app --host 0.0.0.0 --port 8000 --reload"

REM Wait a moment for FastAPI to start
timeout /t 3 /nobreak > nul

REM Start Streamlit
echo Starting Streamlit dashboard on port 8502...
streamlit run streamlit_app.py

echo.
echo Services stopped.
pause