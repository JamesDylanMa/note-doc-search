import pytest
from pipeline.attribute_extractor import AttributeExtractor


@pytest.fixture
def extractor():
    rules = {
        "계약서": {
            "프로젝트명": {"patterns": [r"프로젝트[명\s]*[:\s]*([^\n,]+)"]},
            "계약금액": {"patterns": [r"계약금액[:\s]*([\d,]+)\s*원"]},
            "납기일": {
                "patterns": [r"납기[일\s]*[:\s]*(\d{4}[\.\-/]\d{1,2}[\.\-/]\d{1,2})"]
            },
        }
    }
    return AttributeExtractor(rules)


def test_extract_project_name(extractor):
    text = "프로젝트명: A프로젝트\n계약금액: 1,000,000원"
    attrs = extractor.extract("계약서", text)
    assert attrs["프로젝트명"] == "A프로젝트"


def test_extract_amount(extractor):
    text = "프로젝트명: B프로젝트\n계약금액: 5,000,000원\n납기일: 2024-12-31"
    attrs = extractor.extract("계약서", text)
    assert attrs["계약금액"] == "5,000,000"


def test_extract_date(extractor):
    text = "납기일: 2024-12-31"
    attrs = extractor.extract("계약서", text)
    assert attrs["납기일"] == "2024-12-31"


def test_unknown_type_returns_empty(extractor):
    attrs = extractor.extract("알수없는유형", "아무 텍스트")
    assert attrs == {}


def test_missing_field_returns_none(extractor):
    text = "프로젝트명: C프로젝트"
    attrs = extractor.extract("계약서", text)
    assert attrs["프로젝트명"] == "C프로젝트"
    assert attrs.get("계약금액") is None
