from pathlib import Path

from fastapi.responses import HTMLResponse


def _load_docs_html() -> str:
    template_path = Path(__file__).resolve().parent / "templates" / "docs.html"
    return template_path.read_text(encoding="utf-8")


DOCS_HTML = _load_docs_html()


def get_docs_html() -> HTMLResponse:
    return HTMLResponse(DOCS_HTML)
