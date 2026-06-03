from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
STORAGE_ROOT = PROJECT_ROOT / "storage"
TEXTOS_DIR = STORAGE_ROOT / "textos"
PECAS_DIR = STORAGE_ROOT / "pecas"


def ensure_storage() -> None:
    (STORAGE_ROOT / "ocorrencias").mkdir(parents=True, exist_ok=True)
    TEXTOS_DIR.mkdir(parents=True, exist_ok=True)
    PECAS_DIR.mkdir(parents=True, exist_ok=True)


def save_text(filename: str, content: str) -> Path:
    ensure_storage()
    path = TEXTOS_DIR / filename
    path.write_text(content or "", encoding="utf-8")
    return path


def read_text(filename: str) -> str:
    path = TEXTOS_DIR / filename
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def save_piece(kind: str, content: str) -> Path:
    ensure_storage()
    safe_kind = "".join(ch for ch in kind.lower().replace(" ", "_") if ch.isalnum() or ch == "_")
    path = PECAS_DIR / f"{safe_kind or 'peca'}_simulada.txt"
    path.write_text(content, encoding="utf-8")
    return path
