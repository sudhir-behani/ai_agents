#!/usr/bin/env bash
# setup.sh — creates a Python virtual environment and installs dependencies.
# Run this once from the project root (arxiv-agent/):
#     bash setup.sh
set -e

echo "Creating virtual environment in .venv ..."
python3 -m venv .venv

echo "Activating virtual environment ..."
source .venv/bin/activate

echo "Upgrading pip ..."
python -m pip install --upgrade pip

echo "Installing dependencies from requirements.txt ..."
pip install -r requirements.txt

echo "Installing test tools (pytest) ..."
pip install pytest pytest-mock

if [ ! -f .env ]; then
    echo "Creating .env from .env.example ..."
    cp .env.example .env
    echo "IMPORTANT: open .env and paste your real GROQ_API_KEY before running 'ask' or 'chat'."
fi

echo ""
echo "Setup complete. The virtual environment is now ACTIVE in this shell."
echo "Next time you open a new terminal, activate it again with:"
echo "    source .venv/bin/activate"
echo ""
echo "Try it now:"
echo "    python cli.py search \"LoRA finetuning\" --max 5"
