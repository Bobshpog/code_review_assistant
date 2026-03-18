from tree_sitter_language_pack import get_parser
from app.models.enums import Language

COMMENT_NODE_TYPES: dict[Language, set[str]] = {
    Language.PYTHON: {"comment"},
    Language.TYPESCRIPT: {"comment", "jsx_comment"},
    Language.JAVA: {"line_comment", "block_comment"},
}


def strip_comments(code: str, language: Language) -> str:
    """Remove comments from code using tree-sitter AST.

    Replaces comment text with spaces (preserving line count and character
    offsets so line numbers stay consistent between the two versions).
    """
    lang_key = language.value if language != Language.TYPESCRIPT else "typescript"
    parser = get_parser(lang_key)
    tree = parser.parse(code.encode())

    comment_types = COMMENT_NODE_TYPES[language]
    edits: list[tuple[int, int]] = []

    def collect_comments(node):
        if node.type in comment_types:
            edits.append((node.start_byte, node.end_byte))
        for child in node.children:
            collect_comments(child)

    collect_comments(tree.root_node)

    result = bytearray(code.encode())
    for start, end in edits:
        for i in range(start, end):
            if result[i] != ord("\n"):
                result[i] = ord(" ")

    return result.decode()
