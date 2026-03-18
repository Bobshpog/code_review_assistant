# AI Code Review Assistant — Implementation Plan

> **For Claude:** Execute this plan task-by-task. Each task follows TDD: write failing test → verify failure → implement → verify pass → commit.

**Goal:** Build a full-stack AI code review tool (Python/FastAPI + React/TypeScript) that analyzes submitted code and provides categorized feedback.

**Design:** See `DESIGN.md` for full architecture, type system, prompts, and acceptance criteria.

**Test Commands:**
- Backend all: `cd backend && python -m pytest -v`
- Backend single: `cd backend && python -m pytest tests/path/test_file.py -v`
- Backend coverage: `cd backend && python -m pytest --cov=app --cov-report=term-missing`
- Frontend all: `cd frontend && npm test`
- Frontend single: `cd frontend && npx vitest run src/path/test.test.ts`
- Smoke (needs API key): `cd backend && python -m pytest tests/test_smoke_*.py -v`

**Coverage Target:** 80%+ on all backend modules

**Acceptance Criteria:** See DESIGN.md → "Acceptance Criteria" section (28 checkboxes)

---

## Phase 1: Project Scaffolding (no LLM, no tools — just skeleton)

### Task 1.1: Initialize Git repo + preserve design

**Why first:** The design doc is the single source of truth. If anything goes wrong, we can always recover.

**Steps:**
```bash
cd /Users/alex/workspace/roughcut/code_review_assistant

# Initialize standalone repo (separate from parent roughcut repo)
git init
git branch -M main

# Commit the design doc as the foundation
git add DESIGN.md PLAN.md
git commit -m "docs: design document and implementation plan"
```

**Verify:**
```bash
git log --oneline                    # shows 1 commit
git show --stat HEAD                 # includes DESIGN.md and PLAN.md
cat .git/HEAD                        # refs/heads/main
```

### Task 1.2: Backend skeleton

**Files to create:**
```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py              ← FastAPI app with health endpoint + CORS
│   ├── config.py            ← AppConfig (pydantic-settings)
│   └── models/
│       ├── __init__.py
│       └── enums.py         ← Language, Severity, Category, Source, SSEEventType
├── tests/
│   ├── __init__.py
│   ├── conftest.py          ← shared fixtures
│   └── test_health.py       ← GET /api/health returns 200
├── requirements.txt
├── .env.example
└── .gitignore
```

**TDD:**
1. Create `requirements.txt` per DESIGN.md
2. `python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt` → succeeds
3. Write `test_health.py`:
   ```python
   def test_health(client):
       response = client.get("/api/health")
       assert response.status_code == 200
       assert response.json() == {"status": "ok"}

   def test_cors_headers(client):
       response = client.options("/api/review", headers={"Origin": "http://localhost:5173"})
       assert "access-control-allow-origin" in response.headers
   ```
4. Run: `python -m pytest tests/test_health.py -v` → FAIL
5. Implement `main.py` with FastAPI app, CORS middleware, health endpoint
6. Implement `config.py` with `AppConfig` — verify: `AppConfig()` loads defaults without `.env`
7. Implement `models/enums.py` with all StrEnums — verify: `Language("python")` works, `Language("ruby")` raises ValueError
8. Run test → PASS
9. Commit: `feat: backend skeleton with FastAPI, config, enums, health endpoint`

**Validates:** BR-1 (FastAPI), DL-3 (requirements.txt), DL-4 (local setup)

### Task 1.3: Frontend skeleton

**Files to create:**
```
frontend/
├── src/
│   ├── App.tsx              ← Shell layout (Header + SplitPane placeholder)
│   ├── main.tsx             ← React entry point
│   ├── index.css            ← Tailwind imports
│   └── types/
│       └── review.ts        ← All TypeScript interfaces
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts           ← With /api proxy to backend
├── tailwind.config.js
└── .gitignore
```

**Steps:**
1. `npm create vite@latest frontend -- --template react-ts`
2. Install deps: `npm install @codemirror/state @codemirror/view @codemirror/lang-python @codemirror/lang-javascript @codemirror/lang-java`
3. Install dev deps: `npm install -D tailwindcss @tailwindcss/vite vitest @testing-library/react @testing-library/jest-dom jsdom`
4. Add to `package.json` scripts: `"test": "vitest run"`
5. Create `types/review.ts` with all interfaces (match backend Pydantic models exactly)
6. Create `vite.config.ts` with `/api` proxy
7. Create `App.tsx` shell with header text

**Verify:**
```bash
cd frontend
npm run build     # zero TS errors — proves types compile
npm test          # vitest configured (0 tests is OK at this stage)
npx tsc --noEmit  # TypeScript strict mode passes
```
8. Commit: `feat: frontend skeleton with Vite, TypeScript, Tailwind, CodeMirror deps`

**Validates:** FR-1 (React + TypeScript), FR-6 (Tailwind)

### Task 1.4: Docker + quick start

**Files to create:**
```
backend/Dockerfile
frontend/Dockerfile
frontend/nginx.conf
docker-compose.yml
```

**Steps:**
1. Create Dockerfiles per DESIGN.md
2. Create nginx.conf with SSE proxy settings
3. Create docker-compose.yml

**Verify:**
```bash
docker compose build                          # both images build successfully
docker compose up -d                          # starts (will fail health check without .env, that's OK)
docker compose ps                             # both containers listed
docker compose down
```
4. Commit: `infra: Docker, nginx SSE config, docker-compose`

**Validates:** DL-4 (demo/setup)

---

## Phase 2: Backend Models + Type System

### Task 2.1: Domain models

**Files:**
- Create: `app/models/findings.py` — Finding, LineRange, CodeMetrics
- Create: `app/models/request.py` — ReviewRequest
- Create: `app/models/response.py` — ReviewSummary, SummaryEvent
- Create: `app/models/events.py` — FindingEvent, AgentStartEvent, AgentCompleteEvent, ToolsStartEvent, ToolsCompleteEvent, ErrorEvent
- Create: `app/models/tools.py` — ToolResult, ToolError, ToolRunResult, StaticAnalysisTool ABC
- Test: `tests/test_models.py`

**TDD:**
1. Write tests with specific assertions:
   ```python
   # ReviewRequest validation
   def test_review_request_valid():
       req = ReviewRequest(code="print('hi')", language="python")
       assert req.language == Language.PYTHON

   def test_review_request_empty_code():
       with pytest.raises(ValidationError):
           ReviewRequest(code="", language="python")

   def test_review_request_code_too_long():
       with pytest.raises(ValidationError):
           ReviewRequest(code="x" * 50001, language="python")

   def test_review_request_invalid_language():
       with pytest.raises(ValidationError):
           ReviewRequest(code="x", language="ruby")

   # Finding creation
   def test_finding_complete():
       f = Finding(category="security", severity="critical", source="semgrep",
                   title="SQL injection", description="...", suggestion="Use params")
       assert f.line_range is None
       assert f.fixed_code is None

   # ToolRunResult
   def test_tool_run_result_all_findings():
       r = ToolRunResult(results=[
           ToolResult(source="semgrep", findings=[finding1]),
           ToolResult(source="ruff", findings=[finding2, finding3]),
       ], errors=[])
       assert len(r.all_findings) == 3

   # SSE events serialize correctly
   def test_finding_event_json():
       event = FindingEvent(finding=finding1)
       data = event.model_dump_json()
       assert '"type":"finding"' in data
   ```
2. Run → FAIL
3. Implement all models per DESIGN.md Type System section
4. Run → PASS
5. Run coverage: `python -m pytest tests/test_models.py --cov=app/models --cov-report=term-missing` → 80%+
6. Commit: `feat: Pydantic domain models, request/response, SSE events`

**Validates:** BR-5 (structured feedback), BR-7 (input validation)

---

## Phase 3: Backend Tool Layer

### Task 3.1: Temp file utility + ToolRunner

**Files:**
- Create: `app/tools/tempfile_util.py`
- Create: `app/tools/base.py` — StaticAnalysisTool ABC (if not already in models)
- Create: `app/tools/runner.py` — ToolRunner
- Test: `tests/test_tools/test_runner.py`

**TDD:**
1. Write tests with mock tools:
   ```python
   # Create mock tools
   class MockTool(StaticAnalysisTool):
       name = Source.SEMGREP
       supported_languages = frozenset({Language.PYTHON})
       categories = frozenset({Category.SECURITY})
       async def analyze(self, code, language):
           return ToolResult(source=self.name, findings=[make_finding()])

   class FailingTool(StaticAnalysisTool):
       ...
       async def analyze(self, code, language):
           raise RuntimeError("Tool crashed")

   class SlowTool(StaticAnalysisTool):
       ...
       async def analyze(self, code, language):
           await asyncio.sleep(60)  # will timeout

   # Tests
   async def test_runner_parallel_execution():
       runner = ToolRunner([MockTool(), MockTool2()], timeout=5.0)
       result = await runner.run_all("code", Language.PYTHON)
       assert len(result.results) == 2
       assert len(result.errors) == 0

   async def test_runner_isolates_crash():
       runner = ToolRunner([MockTool(), FailingTool()], timeout=5.0)
       result = await runner.run_all("code", Language.PYTHON)
       assert len(result.results) == 1  # MockTool succeeded
       assert len(result.errors) == 1   # FailingTool errored
       assert "crashed" in result.errors[0].error

   async def test_runner_handles_timeout():
       runner = ToolRunner([MockTool(), SlowTool()], timeout=0.1)
       result = await runner.run_all("code", Language.PYTHON)
       assert len(result.results) == 1
       assert "Timed out" in result.errors[0].error

   async def test_runner_filters_by_language():
       python_tool = MockTool()  # supports Python only
       runner = ToolRunner([python_tool], timeout=5.0)
       result = await runner.run_all("code", Language.TYPESCRIPT)
       assert len(result.results) == 0  # skipped
   ```
2. Run → FAIL
3. Implement ToolRunner per DESIGN.md
4. Run → PASS
5. Coverage: `--cov=app/tools/runner` → 80%+
6. Commit: `feat: ToolRunner with parallel execution, error isolation, timeouts`

**Validates:** BR-7 (error handling)

### Task 3.2: tree-sitter tool

**Files:**
- Create: `app/tools/treesitter_tool.py`
- Test: `tests/test_tools/test_treesitter.py`

**TDD:**
1. Write tests with specific inputs:
   ```python
   async def test_valid_python():
       result = await tool.analyze("def foo():\n  return 1", Language.PYTHON)
       assert len(result.findings) == 0

   async def test_invalid_python():
       result = await tool.analyze("def foo(", Language.PYTHON)
       assert len(result.findings) >= 1
       assert result.findings[0].category == Category.SYNTAX
       assert result.findings[0].line_range is not None

   async def test_invalid_typescript():
       result = await tool.analyze("function foo( {", Language.TYPESCRIPT)
       assert any(f.category == Category.SYNTAX for f in result.findings)

   async def test_invalid_java():
       result = await tool.analyze("public class {", Language.JAVA)
       assert any(f.category == Category.SYNTAX for f in result.findings)
   ```
2. Run → FAIL
3. Implement using `tree-sitter-language-pack`
4. Run → PASS
5. Coverage: 80%+
6. Commit: `feat: tree-sitter syntax validation tool`

**Validates:** AI-1 (syntax analysis), BR-6 (syntax validation)

### Task 3.3: semgrep tool

**Files:**
- Create: `app/tools/semgrep_tool.py`
- Test: `tests/test_tools/test_semgrep.py`

**TDD:**
1. Write tests:
   ```python
   PYTHON_SQL_INJECTION = 'query = "SELECT * FROM users WHERE id = " + str(user_id)\ncursor.execute(query)'
   TS_XSS = 'document.getElementById("x")!.innerHTML = userInput;'

   async def test_python_sql_injection():
       result = await tool.analyze(PYTHON_SQL_INJECTION, Language.PYTHON)
       assert any(f.category == Category.SECURITY for f in result.findings)
       assert any("injection" in f.title.lower() or "sql" in f.title.lower() for f in result.findings)

   async def test_ts_xss():
       result = await tool.analyze(TS_XSS, Language.TYPESCRIPT)
       assert any(f.category == Category.SECURITY for f in result.findings)

   async def test_safe_code_no_findings():
       result = await tool.analyze("x = 1 + 2", Language.PYTHON)
       # May have 0 findings or only non-security findings
       security = [f for f in result.findings if f.category == Category.SECURITY]
       assert len(security) == 0
   ```
2. Run → FAIL
3. Implement: temp file, `semgrep scan --json --config=p/security --max-memory 512 --jobs 1 --timeout 5`, parse JSON, map to Finding
4. Run → PASS
5. Coverage: 80%+
6. Commit: `feat: semgrep security scanning tool`

**Validates:** AI-2 (security review)

### Task 3.4: ruff tool

**Files:**
- Create: `app/tools/ruff_tool.py`
- Test: `tests/test_tools/test_ruff.py`

**TDD:**
1. Write tests:
   ```python
   async def test_missing_type_hints():
       result = await tool.analyze("def foo(x):\n  return x", Language.PYTHON)
       assert any(f.category == Category.STYLE for f in result.findings)

   async def test_unused_import():
       result = await tool.analyze("import os\nx = 1", Language.PYTHON)
       assert any("unused" in f.title.lower() or "F401" in f.title for f in result.findings)

   async def test_skips_typescript():
       assert not tool.supports(Language.TYPESCRIPT)

   async def test_skips_java():
       assert not tool.supports(Language.JAVA)
   ```
2. Run → FAIL
3. Implement: pipe code via stdin to `ruff check --stdin-filename snippet.py --output-format json -`, parse JSON
4. Run → PASS
5. Coverage: 80%+
6. Commit: `feat: ruff style/perf/bugs tool (Python only)`

**Validates:** AI-4 (code quality), FC-4 (style)

### Task 3.5: lizard tool

**Files:**
- Create: `app/tools/lizard_tool.py`
- Test: `tests/test_tools/test_lizard.py`

**TDD:**
1. Write tests:
   ```python
   COMPLEX_PYTHON = """
   def complex(x):
       if x > 0:
           if x > 10:
               if x > 20:
                   for i in range(x):
                       if i % 2:
                           try:
                               pass
                           except:
                               if True:
                                   while True:
                                       break
       return x
   """

   async def test_high_complexity_python():
       result = await tool.analyze(COMPLEX_PYTHON, Language.PYTHON)
       assert any(f.category == Category.PERFORMANCE for f in result.findings)
       assert any("complexity" in f.title.lower() for f in result.findings)

   async def test_simple_function_no_finding():
       result = await tool.analyze("def add(a, b):\n  return a + b", Language.PYTHON)
       perf = [f for f in result.findings if f.category == Category.PERFORMANCE]
       assert len(perf) == 0

   async def test_supports_all_languages():
       assert tool.supports(Language.PYTHON)
       assert tool.supports(Language.TYPESCRIPT)
       assert tool.supports(Language.JAVA)
   ```
2. Run → FAIL
3. Implement: `lizard.analyze_file.analyze_source_code()` string API
4. Run → PASS
5. Coverage: 80%+
6. Commit: `feat: lizard complexity metrics tool`

**Validates:** AI-3 (performance analysis)

### Task 3.6: biome tool

**Files:**
- Create: `app/tools/biome_tool.py`
- Test: `tests/test_tools/test_biome.py`

**TDD:**
1. Write tests:
   ```python
   async def test_ts_innerhtml():
       code = 'document.getElementById("x")!.innerHTML = input;'
       result = await tool.analyze(code, Language.TYPESCRIPT)
       assert any(f.category == Category.SECURITY for f in result.findings)

   async def test_ts_unused_var():
       code = 'const unused = "hello";\nconsole.log("world");'
       result = await tool.analyze(code, Language.TYPESCRIPT)
       assert any("unused" in f.title.lower() for f in result.findings)

   async def test_skips_python():
       assert not tool.supports(Language.PYTHON)

   async def test_skips_java():
       assert not tool.supports(Language.JAVA)

   async def test_binary_missing(monkeypatch):
       monkeypatch.setattr(config, "biome_binary_path", "/nonexistent/biome")
       with pytest.raises(FileNotFoundError):
           await tool.analyze("const x = 1;", Language.TYPESCRIPT)
   ```
2. Run → FAIL
3. Implement: pipe via stdin to `biome lint --stdin-file-path=snippet.ts --reporter=json`, parse JSON
4. Run → PASS (requires biome binary installed — see quick start)
5. Coverage: 80%+
6. Commit: `feat: biome style/security tool (TS/JS only)`

**Validates:** AI-2 (security), AI-4 (quality) for TypeScript

### Task 3.7: Tool routing integration test

**Files:**
- Test: `tests/test_tools/test_routing.py`

**Tests:**
```python
async def test_python_routing():
    runner = ToolRunner(ALL_TOOLS, timeout=10.0)
    result = await runner.run_all(PYTHON_CODE, Language.PYTHON)
    sources = {r.source for r in result.results}
    assert Source.TREESITTER in sources
    assert Source.SEMGREP in sources
    assert Source.RUFF in sources
    assert Source.LIZARD in sources
    assert Source.BIOME not in sources

async def test_typescript_routing():
    runner = ToolRunner(ALL_TOOLS, timeout=10.0)
    result = await runner.run_all(TS_CODE, Language.TYPESCRIPT)
    sources = {r.source for r in result.results}
    assert Source.TREESITTER in sources
    assert Source.SEMGREP in sources
    assert Source.LIZARD in sources
    assert Source.BIOME in sources
    assert Source.RUFF not in sources

async def test_java_routing():
    runner = ToolRunner(ALL_TOOLS, timeout=10.0)
    result = await runner.run_all(JAVA_CODE, Language.JAVA)
    sources = {r.source for r in result.results}
    assert Source.TREESITTER in sources
    assert Source.SEMGREP in sources
    assert Source.LIZARD in sources
    assert Source.RUFF not in sources
    assert Source.BIOME not in sources
```

**Run:** `python -m pytest tests/test_tools/test_routing.py -v` → PASS
**Commit:** `test: tool routing validates correct tools per language`

**Validates:** BR-4 (multi-language)

### Task 3.8: Comment stripping

**Files:**
- Create: `app/guards/comment_stripper.py`
- Test: `tests/test_guards/test_comment_stripper.py`

**TDD:**
1. Write tests: Python `# comment` stripped, TS `//` and `/* */` stripped, Java same. Line count preserved. String content NOT stripped. Injection comment removed.
2. Run → FAIL
3. Implement per DESIGN.md using tree-sitter AST
4. Run → PASS
5. Commit: `feat: comment stripping via tree-sitter for LLM injection defense`

**Validates:** BR-7 (input sanitization)

---

## Phase 4: Backend LLM Layer

### Task 4.1: Extraction

**Files:**
- Create: `app/agents/extraction.py` — `extract_findings()`
- Test: `tests/test_agents/test_extraction.py`

**TDD:**
1. Write tests: valid JSON array → list[Finding], JSON in code fence → extracted, malformed JSON → empty list, hallucinated line numbers → nullified, missing fields → dropped
2. Run → FAIL
3. Implement per DESIGN.md
4. Run → PASS
5. Commit: `feat: LLM output extraction with hallucination validation`

### Task 4.2: AI service (parallel reviewers)

**Files:**
- Create: `app/agents/ai_service.py` — client, call_reviewer, run_parallel_reviewers
- Create: `app/agents/prompts/security.py`
- Create: `app/agents/prompts/performance.py`
- Create: `app/agents/prompts/quality.py`
- Test: `tests/test_agents/test_ai_service.py`

**TDD:**
1. Write tests (mock Anthropic client): 3 reviewers run in parallel, individual timeout returns empty, individual failure returns empty, all succeed returns findings dict
2. Run → FAIL
3. Implement per DESIGN.md: `AsyncAnthropic`, `REVIEWER_CONFIGS`, `call_reviewer` with Haiku + prompt caching, `run_parallel_reviewers` with `asyncio.create_task`
4. Run → PASS
5. Commit: `feat: parallel Haiku reviewers with timeout and error isolation`

**Validates:** BR-2 (AI integration)

### Task 4.3: Post-processing

**Files:**
- Create: `app/post_processing.py` — dedup_findings, score_code, rank_findings, build_summary, post_process
- Test: `tests/test_post_processing.py`

**TDD:**
1. Write tests: dedup removes same-line similar-title duplicates, scoring weights severities correctly, ranking puts critical-security first, summary formats correctly, zero findings handled
2. Run → FAIL
3. Implement per DESIGN.md
4. Run → PASS
5. Commit: `feat: deterministic post-processing — dedup, score, rank, summary`

### Task 4.4: Format utilities

**Files:**
- Create: `app/format.py` — number_lines, format_findings, build_user_message
- Test: `tests/test_format.py`

**TDD:**
1. Write tests: number_lines adds line numbers, format_findings produces readable text, build_user_message constructs valid XML-tagged message (no curly brace crash on Java code)
2. Run → FAIL
3. Implement per DESIGN.md
4. Run → PASS
5. Commit: `feat: format utilities for LLM prompts`

---

## Phase 5: Backend Orchestrator + API

### Task 5.1: Orchestrator

**Files:**
- Create: `app/orchestrator.py` — run_review, sse helper
- Test: `tests/test_orchestrator.py`

**TDD:**
1. Write tests (mock ToolRunner + AI service):
   - Happy path: tools_start → findings → tools_complete → agent_starts → findings → agent_completes → summary
   - SSE event ordering verified
   - Layer 2 failure: tool findings still delivered + ErrorEvent
   - Client disconnect: generator stops (mock request.is_disconnected)
2. Run → FAIL
3. Implement per DESIGN.md orchestrator code
4. Run → PASS
5. Commit: `feat: orchestrator — Layer 1 → Layer 2 → post-processing → SSE`

**Validates:** UJ-4 (loading state), BR-7 (error handling)

### Task 5.2: Review endpoint + error handling

**Files:**
- Modify: `app/main.py` — add POST /api/review, rate limiting, error handlers
- Create: `app/routers/review.py` (or keep in main.py — small app)
- Test: `tests/test_review_endpoint.py`

**TDD:**
1. Write tests:
   ```python
   async def test_valid_request_returns_sse():
       response = client.post("/api/review", json={"code": "x=1", "language": "python"})
       assert response.status_code == 200
       assert response.headers["content-type"] == "text/event-stream; charset=utf-8"

   async def test_missing_code_422():
       response = client.post("/api/review", json={"language": "python"})
       assert response.status_code == 422

   async def test_invalid_language_422():
       response = client.post("/api/review", json={"code": "x", "language": "ruby"})
       assert response.status_code == 422

   async def test_code_too_long_422():
       response = client.post("/api/review", json={"code": "x" * 50001, "language": "python"})
       assert response.status_code == 422

   async def test_empty_code_422():
       response = client.post("/api/review", json={"code": "", "language": "python"})
       assert response.status_code == 422

   async def test_cors_allows_frontend_origin():
       response = client.options("/api/review", headers={
           "Origin": "http://localhost:5173",
           "Access-Control-Request-Method": "POST",
       })
       assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"

   async def test_sse_no_cache_header():
       response = client.post("/api/review", json={"code": "x=1", "language": "python"})
       assert response.headers.get("cache-control") == "no-cache"
   ```
2. Run → FAIL
3. Implement endpoint with StreamingResponse, rate limiting, error handlers
4. Run → PASS
5. Coverage: 80%+
6. Commit: `feat: POST /api/review endpoint with validation, rate limiting, CORS`

**Validates:** BR-1 (FastAPI), BR-3 (submission endpoint), BR-7 (error handling)

---

## Phase 6: Frontend Implementation

### Task 6.1: useStreamingReview hook

**Files:**
- Create: `src/hooks/useStreamingReview.ts`
- Test: `src/hooks/useStreamingReview.test.ts`

**TDD:**
1. Write tests: mock fetch to return SSE stream, verify phase transitions (idle→tools→agents→done), findings accumulated, error handling, abort on cancel, JSON.parse error handled
2. Run → FAIL
3. Implement per DESIGN.md hook code
4. Run → PASS
5. Commit: `feat: useStreamingReview SSE hook with cancellation`

**Validates:** FR-4 (loading states), UJ-4 (loading during analysis)

### Task 6.2: CodeEditor component

**Files:**
- Create: `src/components/CodeEditor.tsx`
- Test: `src/components/CodeEditor.test.tsx`

**TDD:**
1. Write test:
   ```typescript
   test("renders without crashing", () => {
     render(<CodeEditor value="" onChange={() => {}} language="python" />);
     // CodeMirror creates a .cm-editor element
     expect(document.querySelector(".cm-editor")).toBeTruthy();
   });

   test("calls onChange when content changes", async () => {
     const onChange = vi.fn();
     render(<CodeEditor value="" onChange={onChange} language="python" />);
     // Simulate typing by dispatching to the EditorView
     // (CodeMirror doesn't use standard input events)
   });
   ```
2. Run → FAIL
3. Implement CodeMirror 6 with language extensions, controlled value, scrollToLine via ref
4. Run → PASS
5. Verify manually: `npm run dev` → editor renders with syntax highlighting
6. Commit: `feat: CodeMirror 6 editor with syntax highlighting`

**Validates:** FR-2 (code editor), BN-3 (syntax highlighting)

### Task 6.3: LanguageSelect + ReviewButton

**Files:**
- Create: `src/components/LanguageSelect.tsx`
- Create: `src/components/ReviewButton.tsx`

**TDD:**
1. Write tests:
   ```typescript
   // LanguageSelect
   test("renders 3 language options", () => {
     render(<LanguageSelect value="python" onChange={() => {}} disabled={false} />);
     const options = screen.getAllByRole("option");
     expect(options).toHaveLength(3);
   });

   test("disables during review", () => {
     render(<LanguageSelect value="python" onChange={() => {}} disabled={true} />);
     expect(screen.getByRole("combobox")).toBeDisabled();
   });

   // ReviewButton
   test.each([
     ["idle", "Review Code"],
     ["tools", "Scanning..."],
     ["agents", "Analyzing..."],
     ["done", "Review Again"],
     ["error", "Retry"],
   ])("phase %s shows '%s'", (phase, text) => {
     render(<ReviewButton onClick={() => {}} phase={phase as Phase} />);
     expect(screen.getByRole("button")).toHaveTextContent(text);
   });

   test("disabled during tools and agents phases", () => {
     const { rerender } = render(<ReviewButton onClick={() => {}} phase="tools" />);
     expect(screen.getByRole("button")).toBeDisabled();
     rerender(<ReviewButton onClick={() => {}} phase="agents" />);
     expect(screen.getByRole("button")).toBeDisabled();
   });
   ```
2. Run → FAIL
3. Implement both components
4. Run → PASS
5. Commit: `feat: LanguageSelect dropdown + ReviewButton with phase states`

**Validates:** FR-3 (language dropdown), FR-4 (submit button with loading)

### Task 6.4: FindingCard + CategoryGroup + FindingsList

**Files:**
- Create: `src/components/FindingCard.tsx`
- Create: `src/components/CategoryGroup.tsx`
- Create: `src/components/FindingsList.tsx`
- Create: `src/components/SourceBadge.tsx`
- Create: `src/components/SuggestionBlock.tsx`
- Test: `src/components/FindingCard.test.tsx`

**TDD:**
1. Write tests: FindingCard renders title, description, severity icon, source badge, line reference. SuggestionBlock expands on click. CategoryGroup groups by category. FindingsList renders 4 category groups.
2. Run → FAIL
3. Implement per DESIGN.md component specs
4. Run → PASS
5. Commit: `feat: FindingCard, CategoryGroup, FindingsList with categorized display`

**Validates:** FR-5 (categorized feedback), UJ-5 (categorized by type), UJ-6 (detailed explanations), FC-1–4 (all categories)

### Task 6.5: ReviewStatus + ErrorBanner + ScoreBadge

**Files:**
- Create: `src/components/ReviewStatus.tsx` (includes ToolProgress + AgentProgress)
- Create: `src/components/ErrorBanner.tsx`
- Create: `src/components/ScoreBadge.tsx`

**TDD:**
1. Write tests:
   ```typescript
   // ReviewStatus
   test("shows tool finding count", () => {
     render(<ReviewStatus phase="agents" toolFindingCount={5} toolErrorCount={1}
       agents={{ security: "complete", performance: "running", quality: "pending" }} />);
     expect(screen.getByText(/5 findings/)).toBeTruthy();
   });

   test("shows agent status indicators", () => {
     render(<ReviewStatus phase="agents" toolFindingCount={0} toolErrorCount={0}
       agents={{ security: "complete", performance: "running", quality: "pending" }} />);
     expect(screen.getByText(/Security/)).toBeTruthy();
     expect(screen.getByText(/Performance/)).toBeTruthy();
   });

   // ErrorBanner
   test("renders error message with dismiss", () => {
     const onDismiss = vi.fn();
     render(<ErrorBanner error="API failed" onDismiss={onDismiss} />);
     expect(screen.getByText("API failed")).toBeTruthy();
     fireEvent.click(screen.getByRole("button"));
     expect(onDismiss).toHaveBeenCalled();
   });

   // ScoreBadge
   test.each([
     [90, "green"],
     [50, "yellow"],
     [20, "red"],
   ])("score %i renders %s", (score, _color) => {
     render(<ScoreBadge score={score} summary="test" />);
     expect(screen.getByText(`${score}`)).toBeTruthy();
   });
   ```
2. Run → FAIL
3. Implement all three components
4. Run → PASS
5. Commit: `feat: ReviewStatus, ErrorBanner, ScoreBadge`

### Task 6.6: ExportButton

**Files:**
- Create: `src/components/ExportButton.tsx`

**TDD:**
1. Write tests:
   ```typescript
   test("generates markdown with findings", () => {
     const findings: Finding[] = [
       { category: "security", severity: "critical", source: "semgrep",
         title: "SQL injection", description: "...", suggestion: "Use params",
         line_range: { start: 2, end: 2 }, fixed_code: null },
     ];
     const md = generateMarkdown({ findings, summary: { summary: "1 issue", score: 35 },
       language: "python", code: "..." });
     expect(md).toContain("# Code Review Report");
     expect(md).toContain("SQL injection");
     expect(md).toContain("Score: 35/100");
     expect(md).toContain("### Security");
   });

   test("button disabled when no findings", () => {
     render(<ExportButton findings={[]} summary={null} language="python" code="" />);
     expect(screen.getByRole("button")).toBeDisabled();
   });
   ```
2. Run → FAIL
3. Implement markdown generation + file download per DESIGN.md
4. Run → PASS
5. Commit: `feat: markdown export button`

**Validates:** BN-2 (export reports)

### Task 6.7: App layout (wire everything together)

**Files:**
- Modify: `src/App.tsx` — full layout with all components wired to hook

**Steps:**
1. Split pane layout: `flex flex-col md:flex-row`
2. Left panel: LanguageSelect + CodeEditor + ReviewButton
3. Right panel: ReviewStatus + ErrorBanner + ScoreBadge + FindingsList + ExportButton
4. Wire `useStreamingReview` hook to all components
5. Empty state: "Paste code and click Review to get started"
6. Line click: FindingCard → scrollToLine in CodeEditor via ref

**Verify:**
```bash
npm run build          # zero errors
npx tsc --noEmit       # zero type errors
npm test               # all component tests pass
```
7. Manual verification: `npm run dev` → open browser → verify:
   - Empty state visible on first load
   - Language dropdown works
   - Editor accepts code
   - Responsive: resize browser → stacks on narrow viewport
8. Commit: `feat: full app layout with responsive split pane`

**Validates:** FR-6 (responsive), UJ-1–6 (full user journey)

---

## Phase 7: Integration Tests + Smoke Tests

### Task 7.1: Backend smoke tests (needs BEDROCK_API_KEY)

**Files:**
- Create: `tests/test_smoke_python.py`
- Create: `tests/test_smoke_typescript.py`
- Create: `tests/test_smoke_java.py`
- Create: `tests/test_all_categories.py`
- Create: `tests/test_sse_event_ordering.py`
- Create: `test_cases/python_sql_injection.py` + `.expected.json`
- Create: `test_cases/typescript_xss.ts` + `.expected.json`
- Create: `test_cases/java_resource_leak.java` + `.expected.json`

**Tests:**
1. `test_smoke_python.py` — submit PDF example → findings contain "SQL injection", "type hints", "fetchone". Every finding has non-empty `suggestion`.
2. `test_smoke_typescript.py` — submit XSS snippet → innerHTML finding + unused variable
3. `test_smoke_java.py` — submit resource leak → unclosed stream finding
4. `test_all_categories.py` — across all 3, verify security + performance + logic + style all appear
5. `test_sse_event_ordering.py` — tools_start → findings → tools_complete → agent events → summary

**Run:** `cd backend && python -m pytest tests/test_smoke_*.py tests/test_all_categories.py tests/test_sse_event_ordering.py -v`

**Commit:** `test: smoke tests for 3 languages + category coverage + SSE ordering`

**Validates:** EX-1, DL-5, FC-1–4, AI-1–5, UJ-4

### Task 7.2: Frontend integration test

**Files:**
- Create: `src/App.test.tsx`

**Test:** Mock fetch to return a pre-recorded SSE stream. Verify:
- Findings appear grouped by category
- Phase transitions happen in order
- Error state renders ErrorBanner
- Score appears after summary event

**Commit:** `test: frontend integration test with mocked SSE stream`

### Task 7.3: Error resilience tests

**Files:**
- Create: `tests/test_error_resilience.py`

**Tests:**
- All tools fail → LLM findings still delivered
- Claude unavailable → tool findings delivered + ErrorEvent
- Invalid syntax → syntax finding produced
- Null bytes in code → no crash

**Commit:** `test: error resilience — graceful degradation on tool/LLM failures`

**Validates:** BR-7, SM-4

---

## Phase 8: Documentation + Final Validation

### Task 8.1: README.md

**Files:**
- Create: `README.md`

**Content per DESIGN.md RM-1 through RM-5:**
1. Project overview + architecture diagram
2. Quick start (Docker + local dev — copy from DESIGN.md acceptance criteria)
3. API documentation (POST /api/review with request/response schemas, SSE event catalog)
4. Design decisions (top 10 from DESIGN.md table)
5. Known limitations + future improvements

**Verify each section exists:**
```bash
# Check required sections
for section in "Overview" "Quick Start" "API" "Design Decisions" "Limitations"; do
  grep -q "$section" README.md && echo "✓ $section" || echo "✗ MISSING: $section"
done

# Check setup commands are correct
grep -q "docker compose up" README.md && echo "✓ Docker setup"
grep -q "pip install" README.md && echo "✓ Local setup"
grep -q "BEDROCK_API_KEY" README.md && echo "✓ API key docs"
grep -q "POST /api/review" README.md && echo "✓ API endpoint docs"
```

**Commit:** `docs: README with setup, API docs, design decisions`

**Validates:** DL-2, RM-1–5

### Task 8.2: Final acceptance checklist

Run through every checkbox in DESIGN.md "Acceptance Criteria":

```bash
# Quick start works
docker compose up --build
curl http://localhost:8000/api/health

# Submit test review
curl -X POST http://localhost:8000/api/review \
  -H "Content-Type: application/json" \
  -d '{"code":"def foo(x):\n  return eval(x)","language":"python"}'

# All backend tests pass
cd backend && python -m pytest -v

# All frontend tests pass
cd frontend && npm test

# Coverage meets threshold
cd backend && python -m pytest --cov=app --cov-report=term-missing
```

Mark each acceptance criterion as passed. Fix any failures.

**Commit:** `chore: final validation — all acceptance criteria verified`

---

## Task Dependency Graph

```
Phase 1: Scaffolding
  1.1 Git init ─→ 1.2 Backend skeleton ─→ 1.3 Frontend skeleton ─→ 1.4 Docker

Phase 2: Models
  1.2 ─→ 2.1 Domain models

Phase 3: Tools (can parallelize 3.2–3.6)
  2.1 + 3.1 ─→ 3.2 tree-sitter
              ─→ 3.3 semgrep
              ─→ 3.4 ruff
              ─→ 3.5 lizard
              ─→ 3.6 biome
  3.2–3.6 ─→ 3.7 Routing test
  3.2 ─→ 3.8 Comment stripping

Phase 4: LLM (sequential)
  2.1 ─→ 4.1 Extraction ─→ 4.2 AI service ─→ 4.3 Post-processing ─→ 4.4 Format utils

Phase 5: Orchestrator
  3.1 + 4.2 + 4.3 + 4.4 + 3.8 ─→ 5.1 Orchestrator ─→ 5.2 Endpoint

Phase 6: Frontend (can parallelize 6.2–6.6)
  1.3 + 6.1 ─→ 6.2 CodeEditor
             ─→ 6.3 LanguageSelect + ReviewButton
             ─→ 6.4 FindingCard + CategoryGroup
             ─→ 6.5 ReviewStatus + ErrorBanner + ScoreBadge
             ─→ 6.6 ExportButton
  6.2–6.6 ─→ 6.7 App layout

Phase 7: Integration (needs both BE + FE)
  5.2 + 6.7 ─→ 7.1 Smoke tests ─→ 7.2 FE integration ─→ 7.3 Error resilience

Phase 8: Docs
  7.3 ─→ 8.1 README ─→ 8.2 Final validation
```

## Estimated Effort

| Phase | Tasks | Effort | Cumulative |
|-------|-------|--------|-----------|
| 1. Scaffolding | 4 | 2h | 2h |
| 2. Models | 1 | 1h | 3h |
| 3. Tools | 8 | 6h | 9h |
| 4. LLM | 4 | 3h | 12h |
| 5. Orchestrator | 2 | 2h | 14h |
| 6. Frontend | 7 | 5h | 19h |
| 7. Integration | 3 | 2h | 21h |
| 8. Docs + validation | 2 | 1h | 22h |

~22 hours of implementation. Tight for 3 days but achievable with focus.
