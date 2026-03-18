import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from app.models.enums import Language

EXTENSION_MAP: dict[Language, str] = {
    Language.PYTHON: ".py",
    Language.TYPESCRIPT: ".ts",
    Language.JAVA: ".java",
}

@asynccontextmanager
async def write_temp_file(code: str, language: Language):
    ext = EXTENSION_MAP[language]
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=ext, delete=False)
    try:
        tmp.write(code)
        tmp.flush()
        tmp.close()
        yield Path(tmp.name)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
