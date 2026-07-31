# setup.ps1 — creates a Python virtual environment and installs dependencies.
# Run this once from the project root (arxiv-agent\) in PowerShell:
#     .\setup.ps1
#
# If PowerShell blocks the script with an execution-policy error, run this
# once first (in an Administrator PowerShell):
#     Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

Write-Host "Creating virtual environment in .venv ..."
python -m venv .venv
if (-not (Test-Path ".venv\Scripts\Activate.ps1")) {
    Write-Host "Failed to create venv. Make sure Python 3.12+ is installed and on PATH."
    exit 1
}

Write-Host "Activating virtual environment ..."
. .\.venv\Scripts\Activate.ps1

Write-Host "Upgrading pip ..."
python -m pip install --upgrade pip

Write-Host "Installing dependencies from requirements.txt ..."
pip install -r requirements.txt

Write-Host "Installing test tools (pytest) ..."
pip install pytest pytest-mock

if (-not (Test-Path ".env")) {
    Write-Host "Creating .env from .env.example ..."
    Copy-Item .env.example .env
    Write-Host "IMPORTANT: open .env and paste your real GROQ_API_KEY before running 'ask' or 'chat'."
}

Write-Host ""
Write-Host "Setup complete. The virtual environment is now ACTIVE in this window."
Write-Host "Next time you open a new terminal, activate it again with:"
Write-Host "    .venv\Scripts\Activate.ps1"
Write-Host ""
Write-Host "Try it now:"
Write-Host "    python cli.py search `"LoRA finetuning`" --max 5"
