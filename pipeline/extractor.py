from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

EXTENSION_MAP = {
    ".pdf": "pdf",
    ".docx": "word",
    ".doc": "word",
    ".xlsx": "excel",
    ".xls": "excel",
    ".pptx": "ppt",
    ".txt": "text",
    ".csv": "text",
    ".md": "text",
    ".jpg": "image",
    ".jpeg": "image",
    ".png": "image",
    ".tif": "image",
    ".tiff": "image",
    ".bmp": "image",
    ".mp4": "video",
    ".avi": "video",
    ".mov": "video",
    ".zip": "archive",
    ".dxf": "cad",
    ".dwg": "cad",
}


@dataclass
class ExtractionResult:
    text: str = ""
    file_type: str = "unknown"
    metadata: dict = field(default_factory=dict)
    extraction_failed: bool = False


def detect_file_type(file_name: str) -> str:
    ext = Path(file_name).suffix.lower()
    return EXTENSION_MAP.get(ext, "unknown")


def extract_text(file_path: str) -> ExtractionResult:
    path = Path(file_path)
    if not path.exists():
        return ExtractionResult(
            text="",
            file_type=detect_file_type(path.name),
            metadata={"file_name": path.name},
            extraction_failed=True,
        )

    file_type = detect_file_type(path.name)
    metadata = {
        "file_name": path.name,
        "file_size": path.stat().st_size,
        "file_path": str(path),
    }

    try:
        text = _extract_by_type(path, file_type)
    except Exception as e:
        return ExtractionResult(
            text="",
            file_type=file_type,
            metadata={**metadata, "error": str(e)},
            extraction_failed=True,
        )

    return ExtractionResult(text=text, file_type=file_type, metadata=metadata)


def _extract_by_type(path: Path, file_type: str) -> str:
    if file_type == "text":
        return _extract_text_file(path)
    elif file_type == "pdf":
        return _extract_pdf(path)
    elif file_type == "word":
        return _extract_word(path)
    elif file_type == "excel":
        return _extract_excel(path)
    elif file_type == "ppt":
        return _extract_ppt(path)
    elif file_type == "image":
        return _extract_image(path)
    elif file_type == "archive":
        return _extract_archive(path)
    elif file_type == "cad":
        return _extract_cad(path)
    else:
        return ""


def _extract_text_file(path: Path) -> str:
    encodings = ["utf-8", "euc-kr", "cp949"]
    for enc in encodings:
        try:
            return path.read_text(encoding=enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return path.read_text(encoding="utf-8", errors="replace")


def _extract_pdf(path: Path) -> str:
    import pdfplumber

    texts = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                texts.append(text)
    return "\n".join(texts)


def _extract_word(path: Path) -> str:
    from docx import Document

    doc = Document(str(path))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def _extract_excel(path: Path) -> str:
    from openpyxl import load_workbook

    wb = load_workbook(str(path), read_only=True, data_only=True)
    texts = []
    for ws in wb.worksheets:
        for row in ws.iter_rows(values_only=True):
            row_text = " ".join(str(c) for c in row if c is not None)
            if row_text.strip():
                texts.append(row_text)
    wb.close()
    return "\n".join(texts)


def _extract_ppt(path: Path) -> str:
    from pptx import Presentation

    prs = Presentation(str(path))
    texts = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                texts.append(shape.text)
    return "\n".join(texts)


def _extract_image(path: Path) -> str:
    try:
        import pytesseract
        from PIL import Image

        img = Image.open(path)
        return pytesseract.image_to_string(img, lang="kor+eng")
    except ImportError:
        return ""


MAX_ARCHIVE_FILES = 500
MAX_ARCHIVE_SIZE = 1024 * 1024 * 1024  # 1GB
MAX_ARCHIVE_DEPTH = 3
_archive_depth = 0


def _extract_archive(path: Path) -> str:
    global _archive_depth
    import zipfile
    import tempfile

    if _archive_depth >= MAX_ARCHIVE_DEPTH:
        return ""

    texts = []
    try:
        with zipfile.ZipFile(str(path), "r") as zf:
            # ZIP bomb 방어: 총 크기 및 파일 수 확인
            total_size = sum(info.file_size for info in zf.infolist())
            if total_size > MAX_ARCHIVE_SIZE:
                return ""
            if len(zf.infolist()) > MAX_ARCHIVE_FILES:
                return ""

            with tempfile.TemporaryDirectory() as tmpdir:
                zf.extractall(tmpdir)
                _archive_depth += 1
                try:
                    for extracted in Path(tmpdir).rglob("*"):
                        if extracted.is_file():
                            result = extract_text(str(extracted))
                            if result.text:
                                texts.append(result.text)
                finally:
                    _archive_depth -= 1
    except zipfile.BadZipFile:
        return ""
    return "\n\n".join(texts)


def _extract_cad(path: Path) -> str:
    try:
        import ezdxf

        doc = ezdxf.readfile(str(path))
        texts = []
        msp = doc.modelspace()
        for entity in msp:
            if entity.dxftype() == "TEXT":
                texts.append(entity.dxf.text)
            elif entity.dxftype() == "MTEXT":
                texts.append(entity.text)
        for layer in doc.layers:
            texts.append(f"LAYER:{layer.dxf.name}")
        return "\n".join(texts)
    except Exception:
        return ""
