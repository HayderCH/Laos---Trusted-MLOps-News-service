@echo off
echo Starting Trusted News Service Dashboard...
echo.

REM Activate virtual environment
call .\.venv\Scripts\activate.bat

REM Start FastAPI server in background
echo Starting FastAPI server on port 8000...
start "FastAPI Server" cmd /c "uvicorn src.serving.app:app --host 0.0.0.0 --port 8000 --reload"

REM Wait a moment for FastAPI to start
timeout /t 3 /nobreak > nul

REM Start Streamlit dashboard
echo Starting Streamlit dashboard on port 8501...
streamlit run streamlit_app.py

pause