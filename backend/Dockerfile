FROM python:3.12-slim

WORKDIR /app

# System deps for semgrep (needs git) and biome (standalone binary)
RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl \
    && rm -rf /var/lib/apt/lists/*

# Install biome standalone binary
RUN curl -L https://github.com/biomejs/biome/releases/latest/download/biome-linux-x64 \
    -o /usr/local/bin/biome && chmod +x /usr/local/bin/biome

# Python deps (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download semgrep rules to avoid cold-start on first request
# Must match runtime config (--config=auto in semgrep_tool.py)
RUN semgrep --config=auto --validate

COPY . .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
