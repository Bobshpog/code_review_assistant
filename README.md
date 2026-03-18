# AI Code Review Assistant

A full-stack web application that performs intelligent, multi-step code review using GenAI. Analyzes submitted code in Python, TypeScript, or Java and provides structured feedback covering security, performance, style, and logic issues.

## Architecture

```
User → POST /api/review → FastAPI Backend
                              │
                    ┌─────────┴─────────┐
                    │  Comment Stripping │  (tree-sitter, removes injection vectors)
                    └─────────┬─────────┘
                              │
              ┌───────────────┼───────────────┐
              │               │               │
         tree-sitter      semgrep         ruff/lizard/biome
         (syntax)        (security)       (style/perf/quality)
              │               │               │
              └───────────────┼───────────────┘
                              │ tool findings
                    ┌─────────┴─────────┐
                    │  3 Parallel Claude │  (Haiku reviewers via asyncio.gather)
                    │  Haiku Reviewers   │
                    └─────────┬─────────┘
                              │ + AI findings
                    ┌─────────┴─────────┐
                    │  Post-Processing   │  (deterministic: dedup, score, rank)
                    └─────────┬─────────┘
                              │
                         SSE Stream → React Frontend
```

**Two-layer design:**
1. **Layer 1 (Deterministic):** 5 static analysis tools run in parallel (~0.5s). Every applicable tool runs on every submission — guaranteed, no LLM gatekeeping.
2. **Layer 2 (AI):** 3 Claude Haiku reviewers (security, performance, quality) run in parallel (~1s). Each receives tool findings as context and adds deeper, contextual analysis.
3. **Post-processing:** Deterministic dedup, scoring (0-100), and priority ranking. No LLM needed.

## Quick Start

### Option A: Docker (recommended)

```bash
git clone <repo-url> && cd code_review_assistant

# Configure API key
cp backend/.env.example backend/.env
# Edit backend/.env and set: BEDROCK_API_KEY=your-key-here

# Start everything
docker compose up --build
# Frontend: http://localhost:5173
# Backend:  http://localhost:8000/api/health
```

### Option B: Local Development

```bash
git clone <repo-url> && cd code_review_assistant

# Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Install biome binary (macOS ARM)
mkdir -p bin
curl -L https://github.com/biomejs/biome/releases/latest/download/biome-darwin-arm64 \
  -o bin/biome && chmod +x bin/biome
# Linux: replace biome-darwin-arm64 with biome-linux-x64

# Configure API key
cp .env.example .env
# Edit .env and set: BEDROCK_API_KEY=your-key-here

# Start backend
uvicorn app.main:app --reload --port 8000

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
# Opens at http://localhost:5173
```

### Verification

```bash
# Health check
curl http://localhost:8000/api/health
# → {"status":"ok"}

# Test review
curl -X POST http://localhost:8000/api/review \
  -H "Content-Type: application/json" \
  -d '{"code":"def foo(x):\n  return eval(x)","language":"python"}'
# → SSE stream with findings
```

## API Documentation

### `POST /api/review`

Submit code for review. Returns an SSE (Server-Sent Events) stream.

**Request:**
```json
{
  "code": "def get_user_data(user_id):\n    query = \"SELECT * FROM users WHERE id = \" + str(user_id)\n    cursor.execute(query)\n    return cursor.fetchall()",
  "language": "python"
}
```

- `code`: string, 1-50,000 characters
- `language`: `"python"` | `"typescript"` | `"java"`

**Response:** `text/event-stream` with these event types:

| Event | Fields | When |
|-------|--------|------|
| `tools_start` | — | Pipeline begins |
| `finding` | `finding: {category, severity, source, title, description, line_range, suggestion, fixed_code}` | Each finding (tool or AI) |
| `tools_complete` | `finding_count`, `error_count` | All tools finished |
| `agent_start` | `agent: "security" \| "performance" \| "quality"` | AI reviewer starts |
| `agent_complete` | `agent`, `finding_count` | AI reviewer finished |
| `summary` | `summary`, `score` (0-100) | Review complete |
| `error` | `error`, `detail?` | Error occurred (findings still delivered) |

### `GET /api/health`

Returns `{"status": "ok"}`.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12, FastAPI, Pydantic v2 |
| AI | Anthropic Claude Haiku via AWS Bedrock |
| Static Analysis | tree-sitter, semgrep, ruff, lizard, biome |
| Frontend | React 19, TypeScript, Vite, CodeMirror 6, Tailwind CSS |
| Infrastructure | Docker, nginx (SSE proxy) |

## Design Decisions

| Decision | Why |
|----------|-----|
| Two-layer architecture | Deterministic tools always run (guaranteed findings). LLM adds nuance on top. Graceful degradation if Claude is down. |
| `asyncio.gather` for parallelism | 3 Claude calls is trivially parallelized without a framework. Simpler than Strands/LangGraph. |
| Claude Haiku (not Sonnet) for reviewers | Structured JSON extraction is a focused task. Haiku is 5x cheaper, 3x faster. Sufficient quality. |
| Deterministic post-processing | Dedup, scoring, ranking are mechanical — no LLM needed. Eliminates the most expensive call. |
| Comment stripping (not classification) | Eliminates the prompt injection vector entirely. No BERT model, no false positives, <1ms. |
| CodeMirror 6 (not Monaco) | 43% smaller bundle, mobile support, native line scrolling API. |
| SSE via fetch (not EventSource) | EventSource only supports GET. We POST the code body. |
| 5 tools (not 8) | ruff includes pyflakes + bandit rules. No redundancy, each tool has a distinct purpose. |

## Known Limitations

- **No persistence**: Reviews are stateless. No history or saved reviews.
- **No authentication**: Rate limiting by IP only (10 req/min via slowapi).
- **Java has fewer tools**: 3 deterministic tools vs 4 for Python/TypeScript. Claude compensates.
- **Single-file only**: No multi-file or project analysis.
- **Biome requires binary**: Standalone Rust binary, installed in Docker or manually.
- **Semgrep image size**: ~500MB in Docker due to rule database.

## Testing

```bash
# All backend tests
cd backend && python -m pytest -v --timeout=60

# Coverage
cd backend && python -m pytest --cov=app --cov-report=term-missing

# Frontend build check
cd frontend && npm run build
```

## Project Structure

```
code_review_assistant/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, endpoints
│   │   ├── config.py            # AppConfig (pydantic-settings)
│   │   ├── orchestrator.py      # Pipeline: tools → LLM → post-processing → SSE
│   │   ├── post_processing.py   # Deterministic dedup, score, rank
│   │   ├── format.py            # number_lines, format_findings, build_user_message
│   │   ├── models/              # Pydantic models (Finding, events, request/response)
│   │   ├── tools/               # 5 tool wrappers + ToolRunner
│   │   ├── agents/              # AI service + extraction + prompts
│   │   └── guards/              # Comment stripping
│   ├── tests/                   # pytest suite
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.tsx              # Main layout
│   │   ├── components/          # 13 React components
│   │   ├── hooks/               # useStreamingReview SSE hook
│   │   └── types/               # TypeScript interfaces
│   ├── nginx.conf               # SSE proxy config
│   └── Dockerfile
├── test_cases/                  # 3 sample inputs with expected outputs
├── docker-compose.yml
├── DESIGN.md                    # Full architecture design document
└── README.md
```
