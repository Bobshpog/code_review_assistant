FROM python:3.12-slim

WORKDIR /app

# System deps for semgrep (needs git)
RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl \
    && rm -rf /var/lib/apt/lists/*

# Python deps (cached layer)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Pre-download semgrep rules to avoid cold-start on first request
# Must match runtime config (--config=auto in semgrep_tool.py)
RUN semgrep --config=auto --validate

COPY . .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
