# syntax=docker/dockerfile:1

FROM python:3.12-slim AS base

# Prevent .pyc files and force stdout/stderr to be unbuffered
# (important for seeing Rich/console output in real time)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# System deps: curl is handy for debugging network access to the ArXiv API;
# build-essential covers any package that needs compiling from source.
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python deps first so this layer is cached unless requirements change
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Optional dev/test tools (pytest) — split out so prod images can skip it
# by passing --build-arg INSTALL_DEV=false and adjusting the RUN below.
RUN pip install --no-cache-dir pytest pytest-mock

# Copy the rest of the application
COPY . .

# Run as a non-root user
RUN useradd --create-home appuser && chown -R appuser:appuser /app
USER appuser

# No API keys are baked into the image — pass them at `docker run` time
# with --env-file .env or -e GROQ_API_KEY=...
ENTRYPOINT ["python", "cli.py"]
CMD ["--help"]
