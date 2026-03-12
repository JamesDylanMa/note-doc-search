import pytest
from pathlib import Path
from pipeline.extractor import extract_text, detect_file_type


def test_detect_file_type_txt():
    assert detect_file_type("report.txt") == "text"


def test_detect_file_type_pdf():
    assert detect_file_type("contract.pdf") == "pdf"


def test_detect_file_type_unknown():
    assert detect_file_type("model.xyz") == "unknown"


def test_detect_file_type_cad():
    assert detect_file_type("drawing.dxf") == "cad"
    assert detect_file_type("drawing.dwg") == "cad"


def test_extract_text_from_txt():
    sample = Path(__file__).parent.parent / "sample_data" / "docs" / "sample_report.txt"
    result = extract_text(str(sample))
    assert result.text is not None
    assert "A프로젝트" in result.text
    assert result.file_type == "text"
    assert result.metadata["file_name"] == "sample_report.txt"


def test_extract_text_from_missing_file():
    result = extract_text("/nonexistent/file.txt")
    assert result.text == ""
    assert result.extraction_failed is True
