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
         tree-sitter      semgrep         ruff/lizard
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
                    │  Post-Processing   │  (deterministic: dedup, rank)
                    └─────────┬─────────┘
                              │
                    ┌─────────┴─────────┐
                    │  Report Aggregator │  (Claude Haiku: group related findings)
                    └─────────┬─────────┘
                              │
                         SSE Stream → React Frontend
```

**Three-layer design:**
1. **Layer 1 (Deterministic):** 4 static analysis tools run in parallel. Every applicable tool runs on every submission — guaranteed, no LLM gatekeeping.
2. **Layer 2 (AI Reviewers):** 3 Claude Haiku reviewers (security, performance, quality) run in parallel. Each receives tool findings as context and adds deeper, contextual analysis.
3. **Post-processing:** Deterministic dedup and severity-based ranking. No LLM needed.
4. **Layer 3 (Report Aggregation):** A 4th Claude Haiku call groups semantically related findings into distinct issues with validated coverage — every original finding must appear in exactly one group.

## Quick Start

### Option A: Docker (recommended)

```bash
git clone <repo-url> && cd code_review_assistant

# Configure API key
cp backend/.env.example backend/.env
# Edit backend/.env and set: AWS_BEARER_TOKEN_BEDROCK=your-key-here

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

# Configure API key
cp .env.example .env
# Edit .env and set: AWS_BEARER_TOKEN_BEDROCK=your-key-here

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
| `agent_start` | `agent: "security" \| "performance" \| "quality" \| "report"` | AI reviewer or report aggregator starts |
| `agent_complete` | `agent`, `finding_count`, `error?` | AI reviewer finished (includes error string if that reviewer failed) |
| `summary` | `summary` | Deterministic summary of deduped findings |
| `report` | `issues: [{title, category, severity, line_start, suggestion, fixed_code, source_indices}]`, `coverage` | AI-aggregated report grouping related findings |
| `error` | `error`, `detail?` | Error occurred (findings still delivered) |

### `GET /api/health`

Returns `{"status": "ok"}`.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12, FastAPI, Pydantic v2 |
| AI | Claude Haiku 4.5 via AWS Bedrock, accessed through litellm |
| Static Analysis | tree-sitter, semgrep, ruff, lizard |
| Frontend | React 19, TypeScript, Vite 8, CodeMirror 6, Tailwind CSS v4 |
| Infrastructure | Docker, nginx (SSE proxy) |

## Design Decisions

| Decision | Why |
|----------|-----|
| Two-layer architecture | Deterministic tools always run (guaranteed findings). LLM adds nuance on top. Graceful degradation if Claude is down. |
| `asyncio.gather` for parallelism | 3 Claude calls is trivially parallelized without a framework. Simpler than Strands/LangGraph. |
| Claude Haiku 4.5 (not Sonnet) for reviewers | Structured JSON extraction is a focused task. Haiku is 5x cheaper, 3x faster. Sufficient quality. |
| litellm for LLM access | Abstracts Bedrock auth (bearer token). Supports model switching without code changes. |
| AI report aggregation with validated coverage | Groups related findings into distinct issues. Validates that every original finding is covered — auto-adds any the AI missed. |
| Deterministic post-processing | Dedup and ranking are mechanical — no LLM needed. |
| Comment stripping (not classification) | Eliminates the prompt injection vector entirely. No BERT model, no false positives. |
| CodeMirror 6 (not Monaco) | 43% smaller bundle, mobile support, native line scrolling API. |
| SSE via fetch (not EventSource) | EventSource only supports GET. We POST the code body. |
| 4 tools (not 8) | ruff includes pyflakes + bandit rules. No redundancy, each tool has a distinct purpose. All `pip install`-able, no standalone binaries. |

## Known Limitations

- **No persistence**: Reviews are stateless. No history or saved reviews.
- **No authentication**: Rate limiting by IP only (10 req/min via slowapi).
- **Java has fewer tools**: 3 deterministic tools vs 4 for Python. Claude compensates.
- **Single-file only**: No multi-file or project analysis.
- **Semgrep image size**: ~500MB in Docker due to rule database.

## Testing

```bash
# All backend tests (activate venv first)
cd backend && source .venv/bin/activate
python -m pytest -v --timeout=60

# Coverage
python -m pytest --cov=app --cov-report=term-missing

# Frontend lint + build check
cd frontend && npm run build
```

## Evaluation

An LLM-as-a-judge eval framework validates that the pipeline reliably detects bugs. 58 YAML test cases (172 runnable snippets across Python, TypeScript, and Java) cover security, performance, logic, style, and syntax categories. A stronger model (Sonnet) judges whether Haiku's review output correctly identifies each planted bug, scoring on detection, actionability, category accuracy, severity, and conciseness.

```bash
# Framework self-tests (no LLM calls)
cd backend && pytest eval/tests/ -v

# Mock mode — keyword heuristics, fast CI validation
cd backend && python -m eval --mode mock

# Full live run — Sonnet judges Haiku's output
cd backend && python -m eval --mode live
```

See [`backend/eval/README.md`](backend/eval/README.md) for test case format, configuration, and report details.

## Test Cases

Three sample inputs with expected outputs are in `backend/test_cases/`:

| File | Language | Key Expected Findings |
|------|----------|----------------------|
| `python_sql_injection.py` | Python | Security: SQL injection, Style/Perf findings from ruff or AI |
| `typescript_xss.ts` | TypeScript | Security: innerHTML XSS, possible unused variable |
| `java_resource_leak.java` | Java | Performance/Logic: unclosed stream, broad exception |

Each `.expected.json` file specifies minimum expected finding categories.

## Project Structure

```
code_review_assistant/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, rate limiting, endpoints
│   │   ├── config.py            # AppConfig (pydantic-settings, Bedrock credentials)
│   │   ├── orchestrator.py      # Pipeline: tools → LLM → post-processing → report → SSE
│   │   ├── post_processing.py   # Deterministic dedup, rank, summary
│   │   ├── format.py            # number_lines, format_findings, build_user_message
│   │   ├── models/              # Pydantic models (Finding, SSE events, request/response)
│   │   ├── tools/               # 4 tool wrappers (tree-sitter, semgrep, ruff, lizard) + ToolRunner
│   │   ├── agents/              # AI service (litellm), extraction, prompts, report aggregator
│   │   └── guards/              # Comment stripping (tree-sitter based)
│   ├── tests/                   # pytest suite (unit + integration)
│   ├── eval/                    # LLM-as-a-judge evaluation framework
│   │   ├── cases/               # 58 YAML test cases (172 snippets)
│   │   ├── tests/               # Framework self-tests
│   │   └── README.md            # Full eval documentation
│   ├── test_cases/              # 3 sample inputs with expected outputs
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.tsx              # Main layout (split pane, tabs)
│   │   ├── components/          # 11 React components
│   │   ├── hooks/               # useStreamingReview SSE hook
│   │   └── types/               # TypeScript interfaces
│   ├── nginx.conf               # SSE proxy config
│   └── Dockerfile
├── docker-compose.yml
├── DESIGN.md                    # Full architecture design document
└── README.md
```
