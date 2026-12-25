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

# Optional: download large josaa.sqlite (>100 MB) from GitHub Release during build
ARG SQLITE_RELEASE_URL=""
RUN if [ ! -f "data/artifacts/josaa.sqlite" ] && [ -n "$SQLITE_RELEASE_URL" ]; then \
      echo "Downloading josaa.sqlite from release..." && \
      curl -fsSL "$SQLITE_RELEASE_URL" -o data/artifacts/josaa.sqlite; \
    fi

# Pre-create writable temp dir for ChromaDB working copy
RUN mkdir -p /tmp/seatlogic_chroma

EXPOSE 10000

# Single worker to stay safely below Render Free's 512 MB RAM limit
CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-10000} --workers 1"]
