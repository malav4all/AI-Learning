import re
from pathlib import Path

_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}

# &amp; must stay last, so "&amp;lt;" becomes "&lt;" and not "<"
_HTML_ENTITIES = (
    ("&lt;", "<"),
    ("&gt;", ">"),
    ("&quot;", '"'),
    ("&apos;", "'"),
    ("&#39;", "'"),
    ("&amp;", "&"),
)

_MARKDOWN_SUFFIXES = {".md", ".markdown", ".mdx"}
_MARKUP_SUFFIXES = {".html", ".htm", ".xml", ".xhtml", ".svg", ".jsx", ".tsx", ".vue"}


def looks_like_escaped_source(text: str) -> bool:
    """True when the payload is one real line stuffed with literal \\n sequences."""
    return "\n" not in text.strip() and text.count("\\n") >= 2


def normalize_source_text(text: str) -> str:
    """Turn double-escaped newlines, tabs and quotes into real ones."""
    if not looks_like_escaped_source(text):
        return text
    return re.sub(r'\\([ntr"\\])', lambda m: _ESCAPES[m.group(1)], text)


def unescape_html_entities(text: str) -> str:
    """Undo HTML entities, but only when the whole payload looks escaped."""
    if "<" in text or ">" in text:
        return text
    for entity, raw in _HTML_ENTITIES:
        text = text.replace(entity, raw)
    return text


def strip_markdown_fences(text: str) -> str:
    """Drop a ```lang ... ``` fence that wraps the whole payload."""
    lines = text.strip().split("\n")
    if len(lines) < 2:
        return text
    if not lines[0].startswith("```") or lines[-1].strip() != "```":
        return text
    return "\n".join(lines[1:-1]) + "\n"


def prepare_file_content(path: str, text: str) -> str:
    """Clean up common model formatting mistakes before writing a file."""
    suffix = Path(path).suffix.lower()
    prepared = normalize_source_text(text)
    if suffix not in _MARKDOWN_SUFFIXES:
        prepared = strip_markdown_fences(prepared)
    if suffix not in _MARKUP_SUFFIXES | _MARKDOWN_SUFFIXES:
        prepared = unescape_html_entities(prepared)
    return prepared