# LLM-as-a-Judge Evaluation Framework

Systematic validation that the code review assistant catches bugs across Python, TypeScript, and Java. Generates ~170 buggy code snippets, runs them through the real pipeline, and uses a stronger LLM (Sonnet) to judge detection quality.

## Architecture

```
YAML case ──→ pipeline_client (calls run_review() directly) ──→ findings + report
                                                                      │
                                                              judge (Sonnet) evaluates:
                                                              detected? category? severity?
                                                              actionable? concise?
                                                                      │
                                                              JSON + Markdown report
```

```
eval/
├── cases/              ← YAML test case definitions (58 bug types, 172 runnable cases)
│   ├── security/       ← 15 bug types (sql_injection, xss, ssrf, etc.)
│   ├── performance/    ← 12 bug types (n+1, quadratic loop, memory leak, etc.)
│   ├── logic/          ← 15 bug types (off-by-one, null deref, race condition, etc.)
│   ├── style/          ← 11 bug types (naming, nesting, god class, etc.)
│   └── syntax/         ← 5 bug types (missing delimiter, unclosed bracket, etc.)
├── tests/              ← Framework self-tests (pytest)
├── results/            ← Gitignored run outputs (JSON + Markdown)
├── models.py           ← Pydantic models (TestCase, JudgeVerdict, EvalReport, etc.)
├── config.py           ← EvalConfig settings (env vars with EVAL_ prefix)
├── case_loader.py      ← YAML loader + validation + filtering
├── pipeline_client.py  ← Calls run_review() directly (no HTTP)
├── judge.py            ← LLM judge (Sonnet evaluates Haiku's output)
├── judge_prompts.py    ← Prompt templates for the judge
├── mock_judge.py       ← Deterministic keyword-based judge for CI
├── runner.py           ← EvalRunner orchestration (concurrent pipeline + judge)
├── report.py           ← JSON + Markdown report generation
└── __main__.py         ← CLI entry point
```

## Test Case Format

Each YAML file in `eval/cases/<category>/<bug_type>.yaml`:

```yaml
id: security/sql_injection              # Unique ID: category/bug_type
category: security                      # Must match app Category enum
description: "SQL query via string concat"
difficulty: easy                        # easy | medium | hard

snippets:
  python:
    code: |
      def get_user(user_id):
          query = "SELECT * FROM users WHERE id = " + str(user_id)
          cursor.execute(query)
          return cursor.fetchall()
    bug_line_start: 2                   # Optional: line where bug starts
    bug_line_end: 2                     # Optional: line where bug ends
  typescript:
    code: |
      async function getUser(userId: string) {
        const query = `SELECT * FROM users WHERE id = ${userId}`;
        return await pool.query(query);
      }
    bug_line_start: 2
  java:
    code: |
      public List<User> getUser(String userId) throws SQLException {
          String query = "SELECT * FROM users WHERE id = " + userId;
          return connection.createStatement().executeQuery(query);
      }
    bug_line_start: 2

expected:
  python:
    must_detect: [sql_injection]        # Bug IDs that must be found
    expected_category: security         # Expected finding category
    expected_severity: critical         # Expected severity level
    keywords: [parameterized, prepared] # Must appear in good findings
  typescript:
    must_detect: [sql_injection]
    expected_category: security
    expected_severity: critical
    keywords: [parameterized, prepared, "$1"]
  java:
    must_detect: [sql_injection]
    expected_category: security
    expected_severity: critical
    keywords: [PreparedStatement, parameterized]
```

## Writing New Test Cases

1. Create `eval/cases/<category>/<bug_type>.yaml`
2. Add snippets for all three languages (Python, TypeScript, Java)
3. Set `bug_line_start` to the line containing the core bug
4. Define `expected` with keywords a good reviewer should mention
5. Run `cd backend && pytest eval/tests/test_case_loader.py -v` to validate

## Running Evals

```bash
# Framework self-tests (fast, no LLM calls)
cd backend && pytest eval/tests/ -v

# Mock mode — keyword heuristics, no LLM judge (good for CI)
cd backend && python -m eval --mode mock

# Full live run — Sonnet judges Haiku's output
cd backend && python -m eval --mode live

# Filter by pattern
cd backend && python -m eval --mode live --filter "security/*"

# Single language
cd backend && python -m eval --mode live --language python

# Single category
cd backend && python -m eval --mode mock --category performance

# Verbose output
cd backend && python -m eval --mode mock -v
```

## Test Isolation

Evals are **never** discovered by default `pytest`. Three mechanisms ensure this:

1. **`backend/pytest.ini`** — sets `testpaths = tests`, so `cd backend && pytest` only searches `tests/`
2. **`eval/conftest.py`** — registers `eval` and `eval_live` markers for explicit targeting
3. **Explicit targeting** — eval tests only run via `pytest eval/tests/` or `python -m eval`

## Judge Design

The judge uses a **different, stronger model** (Sonnet) to evaluate Haiku's review output, avoiding self-evaluation blind spots.

### 5 Scoring Dimensions

| Dimension | Weight | What it measures |
|-----------|--------|------------------|
| Detection | 40% | Was the core bug identified in any finding? |
| Actionability | 25% | Is the suggestion useful enough to fix the bug? |
| Category accuracy | 15% | Correct category assigned? |
| Severity accuracy | 10% | Appropriate severity level? |
| Conciseness | 10% | Output not overly verbose? |

### Mock Judge (CI mode)

For fast CI runs without LLM calls. Uses deterministic heuristics:
- Checks if expected keywords appear in findings text
- Verifies category and severity match
- Returns binary pass/fail with composite score

## Reading Reports

Reports are written to `eval/results/` (gitignored) as both JSON and Markdown.

### Markdown report sections

- **Summary table** — detection rate, category accuracy, severity accuracy, etc.
- **Failures** — every bug the pipeline failed to detect, with judge reasoning
- **UX Concerns** — verbose findings (>500 chars), vague suggestions
- **Breakdown by Category** — per-category detection rates and scores
- **Breakdown by Language** — per-language detection rates and scores

### JSON report

Full structured data including all `EvalResult` objects with findings, verdicts, and latency.

## Configuration

All settings via environment variables with `EVAL_` prefix:

| Variable | Default | Description |
|----------|---------|-------------|
| `EVAL_MODE` | `live` | `live` (real LLM judge) or `mock` (keyword heuristics) |
| `EVAL_JUDGE_MODEL` | `bedrock/us.anthropic.claude-sonnet-4-20250514-v1:0` | Model for the judge |
| `EVAL_CONCURRENCY` | `5` | Max concurrent pipeline runs |
| `EVAL_JUDGE_TIMEOUT` | `30.0` | Judge LLM call timeout (seconds) |
| `EVAL_PIPELINE_TIMEOUT` | `45.0` | Pipeline run timeout (seconds) |
| `EVAL_RETRY_COUNT` | `2` | Retries on failure |
| `EVAL_OUTPUT_DIR` | `eval/results` | Report output directory |
| `EVAL_MIN_DETECTION_RATE` | `0.80` | Minimum detection rate (exit 1 if below) |
| `EVAL_CATEGORIES` | all | Comma-separated category filter |
| `EVAL_LANGUAGES` | all | Comma-separated language filter |

## Adding Languages

To support a new language:

1. Add it to `app/models/enums.py:Language`
2. Add snippets and expected entries for the new language in each YAML case file
3. The pipeline client and judge handle any `Language` enum value automatically
