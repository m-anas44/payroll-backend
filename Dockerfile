# Step 1: Use an official Linux environment with Python 3.12
FROM python:3.12-slim

# Step 2: Set the working directory inside the container
WORKDIR /app

# Step 3: Install curl and tar to download the MongoDB library from the internet
RUN apt-get update && apt-get install -y curl tar && rm -rf /var/lib/apt/lists/*

# Step 4: Download and extract the Linux version of the MongoDB encryption library
# This downloads the Linux file and puts it inside /app/lib/
RUN mkdir -p /app/lib && \
    curl -fsSL https://mongodb.com \
    | tar -xz --strip-components=2 -C /app/lib/

# Step 5: Install 'uv' inside the container
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Step 6: Copy dependency configurations and your application code
COPY pyproject.toml uv.lock ./
COPY app/ ./app/

# Step 7: Sync all dependencies directly into the system Python environment
RUN uv sync --frozen --no-dev

# Step 8: Set the environment variable for PyMongo to find the Linux library
ENV CRYPT_SHARED_PATH=/app/lib/mongo_crypt_v1.so

# Step 9: Start your FastAPI application using the synced environment
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
