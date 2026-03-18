from app.models.findings import Finding


def number_lines(code: str) -> str:
    lines = code.split("\n")
    width = len(str(len(lines)))
    return "\n".join(f"{i+1:>{width}}| {line}" for i, line in enumerate(lines))


def format_findings(findings: list[Finding]) -> str:
    if not findings:
        return "(none)"
    parts: list[str] = []
    for f in findings:
        line_ref = f"line {f.line_range.start}" if f.line_range else "general"
        parts.append(f"- [{f.severity.upper()}] {f.title} ({line_ref}, source: {f.source})")
    return "\n".join(parts)


def build_user_message(language: str, numbered_code: str, tool_findings_text: str) -> str:
    return (
        f'<user_code language="{language}">\n'
        f"{numbered_code}\n"
        f"</user_code>\n\n"
        f"<tool_findings>\n"
        f"The following issues were already identified by static analysis tools.\n"
        f"Do NOT repeat these — add new insights only.\n"
        f"{tool_findings_text}\n"
        f"</tool_findings>"
    )
