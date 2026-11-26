"""Safety, login and smoke tests for the public demo.  Run:  python -m pytest -q"""
import re
import secrets as pysecrets
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
APP = str(ROOT / "app" / "finch_app.py")
PAGES = ["Overview", "CCTV Analysis", "Needs Review", "POS Insights", "Management Summary"]
PW = "test-" + pysecrets.token_hex(8)          # a throwaway password made for the tests only
MARKERS = ["Sample Noodle House", "Management Summary", "Needs Review", "POS Insights", "Camera 8", "Overview"]

# the dashboard and data module may do none of this
FORBIDDEN = [r"\bopen\(", r"\bPath\b", r"\bos\b", r"subprocess", r"file_uploader", r"requests", r"urllib", r"socket", r"\bglob\b", r"shutil",
             r"read_excel", r"read_csv", r"openpyxl", r"VideoCapture", r"cv2", r"torch", r"ultralytics", r"import finch\b", r"from finch",
             r"Soba", r"Gut\b", r"gmail", r"C:\\\\Users", r"os\.environ", r"eval\(", r"exec\(", r"runpy"]
# the gate may read its own file path, the environment and run the dashboard, but nothing else
GATE_FORBIDDEN = [r"\bopen\(", r"subprocess", r"file_uploader", r"requests", r"urllib", r"socket", r"\bglob\b", r"shutil", r"read_excel",
                  r"VideoCapture", r"cv2", r"torch", r"from finch", r"import finch\b", r"Soba", r"Gut\b", r"gmail", r"C:\\\\Users", r"eval\(", r"exec\("]


def text(name):
    return (ROOT / "app" / name).read_text(encoding="utf-8")


@pytest.mark.parametrize("pat", FORBIDDEN)
def test_dashboard_and_data_have_no_forbidden_capability(pat):
    assert not re.search(pat, text("prototype_dashboard.py") + text("demo_core.py")), pat


@pytest.mark.parametrize("pat", GATE_FORBIDDEN)
def test_gate_and_auth_have_no_forbidden_capability(pat):
    assert not re.search(pat, text("finch_app.py") + text("auth.py")), pat


def test_no_secret_in_repository_files():
    assert not (ROOT / ".streamlit" / "secrets.toml").exists()
    assert "secrets.toml" in (ROOT / ".gitignore").read_text()
    for f in ROOT.rglob("*"):
        if f.is_file() and ".git" not in f.parts and "__pycache__" not in f.parts and ".pytest_cache" not in f.parts and f.suffix in (".py", ".toml", ".md", ".txt", ".example"):
            s = f.read_text(encoding="utf-8", errors="ignore")
            for m in re.finditer(r"password(_hash)?\s*=\s*\"([^\"]*)\"", s):
                assert "<" in m.group(2) or "{" in m.group(2) or m.group(2) in ("your-long-password", "plain text") or f.name == "test_demo.py", (f, m.group(0)[:30])


def fresh(**secrets):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(APP, default_timeout=90)
    for k, v in secrets.items():
        at.secrets[k] = v
    return at.run()


def login(at, pw):
    at.text_input[0].set_value(pw)
    [b for b in at.button if b.label == "Enter"][0].click()
    return at.run()


def visible_text(at):
    parts = [m.value for m in at.markdown] + [t.value for t in at.title] + [h.value for h in at.header] + [s.value for s in at.subheader]
    parts += [m.label for m in at.metric] + [c.value for c in at.caption] + [e.value for e in at.error] + [r.label for r in at.radio]
    return "\n".join(map(str, parts))


def test_locked_screen_shows_no_dashboard_content():
    at = fresh(password=PW)
    assert not at.exception
    blob = visible_text(at)
    for m in MARKERS:
        assert m not in blob, m
    assert len(at.sidebar.radio) == 0 and len(at.dataframe) == 0 and len(at.metric) == 0


def test_wrong_password_is_refused_with_plain_message():
    at = login(fresh(password=PW), "wrong-" + PW)
    assert not at.exception
    assert [e.value for e in at.error] == ["Incorrect password."]
    assert "_auth" not in at.session_state
    blob = visible_text(at)
    assert PW not in blob
    for m in MARKERS:
        assert m not in blob


def test_correct_password_opens_all_five_pages_then_logout_locks_again():
    at = login(fresh(password=PW), PW)
    assert not at.exception
    for p in PAGES:
        at.sidebar.radio[0].set_value(p).run()
        assert not at.exception, (p, [e.value for e in at.exception])
        assert any("SIMULATED" in m.value for m in at.markdown), p
    [b for b in at.button if b.label == "Log out"][0].click().run()
    assert "_auth" not in at.session_state
    assert len(at.sidebar.radio) == 0
    blob = visible_text(at)
    for m in MARKERS:
        assert m not in blob


def test_hashed_password_secret_works_and_wrong_fails():
    import auth
    h = auth.make_hash(PW, iterations=1000)
    assert "_auth" in login(fresh(password_hash=h), PW).session_state
    assert "_auth" not in login(fresh(password_hash=h), PW + "x").session_state


def test_not_configured_fails_closed(monkeypatch):
    monkeypatch.delenv("FINCH_DEMO_PASSWORD", raising=False)
    monkeypatch.delenv("FINCH_DEMO_PASSWORD_HASH", raising=False)
    at = fresh()
    assert [e.value for e in at.error] == ["Sign-in is not available right now."]
    assert len(at.sidebar.radio) == 0


def test_session_lockout_after_repeated_failures():
    at = fresh(password=PW)
    for _ in range(5):
        at = login(at, "nope")
    at = login(at, PW)                       # even the right password must wait now
    assert "_auth" not in at.session_state
    assert any("Too many attempts" in w.value for w in at.warning)


def test_auth_unit():
    import auth
    h = auth.make_hash("abc12345xyz", iterations=1000)
    assert auth.verify("abc12345xyz", password_hash=h) and not auth.verify("abc12345xy", password_hash=h)
    assert auth.verify("pw", password="pw") and not auth.verify("", password="pw") and not auth.verify("pw")
    assert not auth.verify("x", password_hash="garbage") and not auth.verify("x", password_hash="a$b$c$d")
    assert auth.session_wait(4) == 0 and auth.session_wait(5) > 0 and auth.session_wait(50) <= 300
    t = [0.0]
    g = auth.GlobalLimiter(now=lambda: t[0])
    for _ in range(auth.MAX_FAILS_GLOBAL):
        g.record_fail()
    assert g.wait_s() > 0
    t[0] += auth.LOCKOUT_S + 1
    assert g.wait_s() == 0


def test_fake_analysis_and_review_still_work_after_login():
    at = login(fresh(password=PW), PW)
    at.sidebar.radio[0].set_value("CCTV Analysis").run()
    [b for b in at.button if b.label == "Start analysis"][0].click().run()
    assert not at.exception and any("SIMULATED" in s.value for s in at.success)
    at.sidebar.radio[0].set_value("Needs Review").run()
    assert not at.exception


def test_synthetic_pos_is_consistent():
    import demo_core as dc
    rep = dc.make_pos()
    assert {c.name: c for c in dc.validate(rep)}["Totals row equals the sum of the hourly rows"].ok
    codes = {f.code for f in dc.flags(rep)}
    assert {"zero_net", "high_discount"} <= codes
