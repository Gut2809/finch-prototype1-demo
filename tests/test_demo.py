"""Safety + smoke tests for the public demo.  Run:  python -m pytest -q"""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
APP = ROOT / "app" / "finch_app.py"
PAGES = ["Overview", "CCTV Analysis", "Needs Review", "POS Insights", "Management Summary"]
FORBIDDEN = [r"\bopen\(", r"\bPath\b", r"\bos\b", r"subprocess", r"file_uploader", r"requests", r"urllib", r"socket", r"\bglob\b", r"shutil",
             r"read_excel", r"read_csv", r"openpyxl", r"VideoCapture", r"cv2", r"torch", r"ultralytics", r"import finch\b", r"from finch",
             r"Soba", r"Gut\b", r"gmail", r"C:\\\\Users", r"os\.environ", r"eval\(", r"exec\("]


def source():
    return "\n".join(f.read_text(encoding="utf-8") for f in (ROOT / "app").glob("*.py"))


@pytest.mark.parametrize("pat", FORBIDDEN)
def test_no_forbidden_capability(pat):
    assert not re.search(pat, source()), pat


def test_every_page_renders_with_no_error():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    assert not at.exception
    for p in PAGES:
        at.sidebar.radio[0].set_value(p).run()
        assert not at.exception, (p, [e.value for e in at.exception])
        assert any("SIMULATED" in m.value for m in at.markdown), p


def test_fake_analysis_and_review_save():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(APP), default_timeout=90).run()
    at.sidebar.radio[0].set_value("CCTV Analysis").run()
    [b for b in at.button if b.label == "Start analysis"][0].click().run()
    assert not at.exception
    assert any("SIMULATED" in s.value for s in at.success)
    at.sidebar.radio[0].set_value("Needs Review").run()
    assert not at.exception


def test_synthetic_pos_is_consistent():
    import demo_core as dc
    rep = dc.make_pos()
    checks = {c.name: c for c in dc.validate(rep)}
    assert checks["Totals row equals the sum of the hourly rows"].ok
    assert any(f.code == "zero_net" for f in dc.flags(rep))
    assert any(f.code == "high_discount" for f in dc.flags(rep))
