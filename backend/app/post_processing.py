from difflib import SequenceMatcher
from app.models.enums import Severity, Category
from app.models.findings import Finding
from app.models.response import ReviewSummary

SEVERITY_WEIGHTS = {Severity.CRITICAL: 25, Severity.WARNING: 10, Severity.INFO: 3}
CATEGORY_ORDER = {Category.SECURITY: 0, Category.LOGIC: 1, Category.PERFORMANCE: 2, Category.STYLE: 3, Category.SYNTAX: 4}


def dedup_findings(findings: list[Finding]) -> list[Finding]:
    unique: list[Finding] = []
    for f in findings:
        is_dup = any(
            f.line_range == u.line_range
            and SequenceMatcher(None, f.title.lower(), u.title.lower()).ratio() > 0.7
            for u in unique
        )
        if not is_dup:
            unique.append(f)
    return unique


def score_code(findings: list[Finding]) -> int:
    penalty = sum(SEVERITY_WEIGHTS[f.severity] for f in findings)
    return max(0, 100 - penalty)


def rank_findings(findings: list[Finding]) -> list[Finding]:
    return sorted(findings, key=lambda f: (
        {Severity.CRITICAL: 0, Severity.WARNING: 1, Severity.INFO: 2}[f.severity],
        CATEGORY_ORDER.get(f.category, 9),
    ))


def build_summary(findings: list[Finding], score: int) -> str:
    if not findings:
        return f"No issues found. Score: {score}/100."
    by_severity = {s: 0 for s in Severity}
    for f in findings:
        by_severity[f.severity] += 1
    parts = []
    if by_severity[Severity.CRITICAL]:
        parts.append(f"{by_severity[Severity.CRITICAL]} critical")
    if by_severity[Severity.WARNING]:
        parts.append(f"{by_severity[Severity.WARNING]} warnings")
    if by_severity[Severity.INFO]:
        parts.append(f"{by_severity[Severity.INFO]} suggestions")
    return f"Found {len(findings)} issues ({', '.join(parts)}). Score: {score}/100."


def post_process(all_findings: list[Finding]) -> ReviewSummary:
    unique = dedup_findings(all_findings)
    ranked = rank_findings(unique)
    score = score_code(unique)
    summary = build_summary(unique, score)
    return ReviewSummary(summary=summary, score=score, findings=ranked)
