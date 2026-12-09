"""Document loader for PDF, HTML, Markdown, and TXT security documents."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError


class DocumentLoadError(Exception):
    """Base exception for document loading failures."""


class DocumentNotFoundError(DocumentLoadError):
    """Raised when the target document path does not exist."""


class UnsupportedFormatError(DocumentLoadError):
    """Raised when the document extension is not supported."""


class EmptyDocumentError(DocumentLoadError):
    """Raised when a document contains no extractable text."""


@dataclass(frozen=True)
class DocumentSection:
    """A logical section or page extracted from a source document."""

    text: str
    section: str | None = None
    page_number: int | None = None
    source_url: str | None = None


@dataclass(frozen=True)
class LoadedDocument:
    """Consistent internal representation of a loaded source document."""

    filename: str
    file_format: str
    title: str | None = None
    source_url: str | None = None
    sections: list[DocumentSection] = field(default_factory=list)


class _HTMLTextExtractor(HTMLParser):
    """Minimal HTML-to-text extractor that preserves headings and ignores scripts/styles."""

    _SKIP_TAGS = frozenset({"script", "style", "noscript", "svg"})
    _HEADING_TAGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})
    _BLOCK_TAGS = frozenset({"p", "div", "li", "tr", "pre", "code", "br", "section", "article"})

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._in_title = False
        self._in_heading = False
        self.title: str | None = None
        self._current_heading: str | None = None
        self._heading_buf: list[str] = []
        self._text_buf: list[str] = []
        self.sections: list[DocumentSection] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in self._SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth > 0:
            return
        if tag == "title":
            self._in_title = True
        elif tag in self._HEADING_TAGS:
            self._flush_section()
            self._in_heading = True
            self._heading_buf = []
        elif tag in self._BLOCK_TAGS:
            self._text_buf.append("\n")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in self._SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if self._skip_depth > 0:
            return
        if tag == "title":
            self._in_title = False
        elif tag in self._HEADING_TAGS and self._in_heading:
            self._in_heading = False
            heading_text = " ".join("".join(self._heading_buf).split())
            if heading_text:
                self._current_heading = heading_text
                self._text_buf.append(f"\n{heading_text}\n")
        elif tag in self._BLOCK_TAGS:
            self._text_buf.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        if self._in_title and self.title is None:
            cleaned = " ".join(data.split())
            if cleaned:
                self.title = cleaned
        if self._in_heading:
            self._heading_buf.append(data)
        else:
            self._text_buf.append(data)

    def _flush_section(self) -> None:
        content = "".join(self._text_buf).strip()
        if content:
            self.sections.append(
                DocumentSection(text=content, section=self._current_heading, page_number=None)
            )
        self._text_buf = []

    def finalize(self) -> list[DocumentSection]:
        """Flush any remaining buffered text and return extracted sections."""
        self._flush_section()
        return self.sections


def _load_pdf(path: Path) -> LoadedDocument:
    try:
        reader = PdfReader(str(path))
    except (PdfReadError, OSError, ValueError) as exc:
        raise DocumentLoadError(f"Failed to read PDF '{path.name}': {exc}") from exc

    sections: list[DocumentSection] = []
    for idx, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception as exc:
            raise DocumentLoadError(
                f"Failed to extract text from '{path.name}' page {idx}: {exc}"
            ) from exc
        if text.strip():
            sections.append(DocumentSection(text=text, section=None, page_number=idx))

    if not sections:
        raise EmptyDocumentError(f"PDF '{path.name}' contains no extractable text.")

    title: str | None = None
    if reader.metadata and reader.metadata.title:
        title = str(reader.metadata.title).strip() or None

    return LoadedDocument(
        filename=path.name,
        file_format="pdf",
        title=title,
        sections=sections,
    )


def _load_html(path: Path) -> LoadedDocument:
    try:
        raw_html = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise DocumentLoadError(f"Failed to read HTML '{path.name}': {exc}") from exc

    if not raw_html.strip():
        raise EmptyDocumentError(f"HTML '{path.name}' is empty.")

    parser = _HTMLTextExtractor()
    parser.feed(raw_html)
    parser.close()
    sections = parser.finalize()

    if not sections:
        raise EmptyDocumentError(f"HTML '{path.name}' contains no extractable text.")

    return LoadedDocument(
        filename=path.name,
        file_format="html",
        title=parser.title,
        sections=sections,
    )


def _load_markdown(path: Path) -> LoadedDocument:
    try:
        raw_md = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise DocumentLoadError(f"Failed to read Markdown '{path.name}': {exc}") from exc

    if not raw_md.strip():
        raise EmptyDocumentError(f"Markdown '{path.name}' is empty.")

    sections: list[DocumentSection] = []
    current_heading: str | None = None
    title: str | None = None
    buf: list[str] = []

    for line in raw_md.splitlines():
        heading_match = re.match(r"^(#{1,6})\s+(.+?)\s*$", line)
        if heading_match:
            content = "\n".join(buf).strip()
            if content:
                sections.append(DocumentSection(text=content, section=current_heading))
                buf = []
            current_heading = heading_match.group(2).strip()
            if title is None and len(heading_match.group(1)) == 1:
                title = current_heading
            buf.append(line)
        else:
            buf.append(line)

    tail = "\n".join(buf).strip()
    if tail:
        sections.append(DocumentSection(text=tail, section=current_heading))

    if not sections:
        raise EmptyDocumentError(f"Markdown '{path.name}' contains no extractable text.")

    return LoadedDocument(
        filename=path.name,
        file_format="markdown",
        title=title,
        sections=sections,
    )


def _load_txt(path: Path) -> LoadedDocument:
    try:
        raw_txt = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise DocumentLoadError(f"Failed to read TXT '{path.name}': {exc}") from exc

    if not raw_txt.strip():
        raise EmptyDocumentError(f"TXT '{path.name}' is empty.")

    return LoadedDocument(
        filename=path.name,
        file_format="txt",
        title=None,
        sections=[DocumentSection(text=raw_txt, section=None, page_number=None)],
    )


SUPPORTED_EXTENSIONS: dict[str, str] = {
    ".pdf": "pdf",
    ".html": "html",
    ".htm": "html",
    ".md": "markdown",
    ".markdown": "markdown",
    ".txt": "txt",
}


def load_document(
    file_path: str | Path,
    source_url: str | None = None,
) -> LoadedDocument:
    """Load a supported security document (PDF, HTML, Markdown, TXT) into sections."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise DocumentNotFoundError(f"Document not found: {path}")

    ext = path.suffix.lower()
    fmt = SUPPORTED_EXTENSIONS.get(ext)
    if fmt is None:
        raise UnsupportedFormatError(
            f"Unsupported file format '{ext}' for '{path.name}'. "
            f"Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    if fmt == "pdf":
        loaded = _load_pdf(path)
    elif fmt == "html":
        loaded = _load_html(path)
    elif fmt == "markdown":
        loaded = _load_markdown(path)
    else:
        loaded = _load_txt(path)

    if source_url is None:
        return loaded

    return LoadedDocument(
        filename=loaded.filename,
        file_format=loaded.file_format,
        title=loaded.title,
        source_url=source_url,
        sections=[
            DocumentSection(
                text=sec.text,
                section=sec.section,
                page_number=sec.page_number,
                source_url=source_url,
            )
            for sec in loaded.sections
        ],
    )
