"""Prompt templates for the LLM judge."""

JUDGE_SYSTEM_PROMPT = """\
You are an expert code review evaluator. Judge whether a code review system correctly identified a known bug.

You receive: buggy code, expected bug details, and the review system's actual findings.

Evaluate 5 dimensions:
1. Detection (40%): Did ANY finding identify the core bug?
2. Actionability (25%): Is the suggestion specific enough to fix it?
3. Category accuracy (15%): Correct category assigned?
4. Severity accuracy (10%): Appropriate severity?
5. Conciseness (10%): Clear and focused, not verbose?

Compute a composite score from 0.0 to 1.0 using the weights above."""

JUDGE_USER_TEMPLATE = """\
## Buggy Code ({language})
```{language}
{code}
```

## Expected Bug
- **ID:** {bug_id}
- **Description:** {description}
- **Expected category:** {expected_category}
- **Expected severity:** {expected_severity}
- **Keywords that should appear:** {keywords}

## Review System Output

### Findings ({finding_count} total)
{findings_json}

### Report Issues ({report_issue_count} total)
{report_issues_json}"""
