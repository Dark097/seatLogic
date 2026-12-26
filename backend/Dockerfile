# Slim production image for SeatLogic FastAPI Backend (Render Free — 512 MB RAM)
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    CHROMA_WORKING_DIR=/tmp/seatlogic_chroma \
    PORT=10000

WORKDIR /app

# Install curl only for optional artifact download during build
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Install slim production dependencies (no PyTorch, no Pandas, no PDF libs)
COPY requirements-prod.txt .
RUN pip install --upgrade pip && pip install -r requirements-prod.txt

# Copy backend code & small committed artifacts (chroma_db, kg.json, manifests)
COPY api/ ./api/
COPY src/ ./src/
COPY data/artifacts/ ./data/artifacts/

# Download verified josaa.sqlite (>100 MB) from GitHub Release during build
ARG SQLITE_RELEASE_URL="https://github.com/Dark097/seatLogic/releases/download/v1.0.0/josaa.sqlite"
RUN set -eu; \
    DEFAULT_URL="https://github.com/Dark097/seatLogic/releases/download/v1.0.0/josaa.sqlite"; \
    URL="$(printf '%s' "${SQLITE_RELEASE_URL:-}" | tr -d '[:space:]')"; \
    if [ -z "$URL" ]; then URL="$DEFAULT_URL"; fi; \
    check_db() { \
      python -c "import sqlite3, os; p='data/artifacts/josaa.sqlite'; assert os.path.exists(p) and os.path.getsize(p) > 100000000, f'Bad size: {os.path.getsize(p) if os.path.exists(p) else -1}'; c=sqlite3.connect(p); n=c.execute('SELECT COUNT(*) FROM or_cr').fetchone()[0]; assert n > 100000, f'Low row count: {n}'; print(f'Verified josaa.sqlite: {os.path.getsize(p)} bytes, {n} rows')"; \
    }; \
    echo "Downloading josaa.sqlite from: $URL"; \
    curl -fSL --retry 3 --retry-delay 2 "$URL" -o data/artifacts/josaa.sqlite || true; \
    if ! check_db; then \
      echo "Downloaded file from SQLITE_RELEASE_URL was invalid (e.g. HTML page). Downloading from verified default URL..."; \
      rm -f data/artifacts/josaa.sqlite; \
      curl -fSL --retry 3 --retry-delay 2 "$DEFAULT_URL" -o data/artifacts/josaa.sqlite; \
      check_db; \
    fi

# Pre-create writable temp dir for ChromaDB working copy
RUN mkdir -p /tmp/seatlogic_chroma

EXPOSE 10000

# Single worker to stay safely below Render Free's 512 MB RAM limit
CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-10000} --workers 1"]
