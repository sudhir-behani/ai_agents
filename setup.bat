@echo off
REM setup.bat — creates a Python virtual environment and installs dependencies.
REM Run this once from the project root (arxiv-agent\) in cmd.exe:
REM     setup.bat

echo Creating virtual environment in .venv ...
python -m venv .venv
if errorlevel 1 (
    echo Failed to create venv. Make sure Python 3.12+ is installed and on PATH.
    exit /b 1
)

echo Activating virtual environment ...
call .venv\Scripts\activate.bat

echo Upgrading pip ...
python -m pip install --upgrade pip

echo Installing dependencies from requirements.txt ...
pip install -r requirements.txt

echo Installing test tools (pytest) ...
pip install pytest pytest-mock

if not exist .env (
    echo Creating .env from .env.example ...
    copy .env.example .env
    echo IMPORTANT: open .env and paste your real GROQ_API_KEY before running "ask" or "chat".
)

echo.
echo Setup complete. The virtual environment is now ACTIVE in this window.
echo Next time you open a new terminal, activate it again with:
echo     .venv\Scripts\activate.bat
echo.
echo Try it now:
echo     python cli.py search "LoRA finetuning" --max 5
