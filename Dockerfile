# Step 1: Use official Debian 12 (bookworm) Linux environment with Python 3.12
FROM python:3.12-slim

# Step 2: Set working directory
WORKDIR /app

# Step 3: Install curl and ca-certificates for downloading dependencies securely
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Step 4: Download MongoDB crypt_shared library for Debian 12 (x86_64)
# This extracts mongo_crypt_v1.so into /app/lib/
RUN mkdir -p /tmp/crypt /app/lib && \
    curl -fsSL https://downloads.mongodb.com/linux/mongo_crypt_shared_v1-linux-x86_64-enterprise-debian12-8.0.4.tgz | tar -xz -C /tmp/crypt && \
    find /tmp/crypt -name "mongo_crypt_v1.so" -exec cp {} /app/lib/mongo_crypt_v1.so \; && \
    chmod 755 /app/lib/mongo_crypt_v1.so && \
    rm -rf /tmp/crypt

# Step 5: Install 'uv' binary from the official image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Step 6: Configure environment variables
# - Add uv virtualenv (/app/.venv/bin) to PATH so 'uvicorn' and 'python' run out of the box
# - Point PyMongo CSFLE to the downloaded Linux shared library
# - Set default PORT for Render / local fallback
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH" \
    CRYPT_SHARED_PATH=/app/lib/mongo_crypt_v1.so \
    PORT=8000

# Step 7: Copy dependency files first for layer caching
COPY pyproject.toml uv.lock ./

# Step 8: Install dependencies into virtual environment without re-installing when code changes
RUN uv sync --frozen --no-dev --no-install-project

# Step 9: Copy application code
COPY app/ ./app/
COPY README.md ./

# Step 10: Final sync to complete installation
RUN uv sync --frozen --no-dev

# Step 11: Expose default port
EXPOSE 8000

# Step 12: Start FastAPI with Uvicorn, dynamically binding to Render's $PORT
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

