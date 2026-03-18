from enum import StrEnum

class Language(StrEnum):
    PYTHON = "python"
    TYPESCRIPT = "typescript"
    JAVA = "java"

class Severity(StrEnum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"

class Category(StrEnum):
    SYNTAX = "syntax"
    SECURITY = "security"
    PERFORMANCE = "performance"
    LOGIC = "logic"
    STYLE = "style"

class Source(StrEnum):
    TREESITTER = "tree-sitter"
    SEMGREP = "semgrep"
    LIZARD = "lizard"
    RUFF = "ruff"
    BIOME = "biome"
    AI = "ai"

class SSEEventType(StrEnum):
    TOOLS_START = "tools_start"
    TOOLS_COMPLETE = "tools_complete"
    AGENT_START = "agent_start"
    AGENT_COMPLETE = "agent_complete"
    FINDING = "finding"
    SUMMARY = "summary"
    REPORT = "report"
    ERROR = "error"
