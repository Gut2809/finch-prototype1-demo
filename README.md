# FINCH Prototype 1 - public demo (SYNTHETIC DATA ONLY)

A frozen copy of the five-page FINCH owner dashboard (Overview, CCTV Analysis, Needs Review, POS Insights, Management Summary),
rebuilt on **invented** data so it can be shared for UI/UX testing.

**What is simulated:** the restaurant ("Sample Noodle House (fictional)"), both cameras, all analysis results, review items, the
"evidence clip" (a schematic animation, not footage) and the hourly sales. Every page carries a SIMULATED banner.

**What this demo cannot do (checked by `tests/test_demo.py`):** read any file, accept an upload, start a process or analysis,
open a camera or video, use the network, or import the real FINCH code. Nothing a visitor types is stored; review notes live only
in that visitor's browser session.

The real Prototype 1 is preserved in the main FINCH repository as git tag `prototype-1` (commit 7893ba0).

## Run locally
    python -m pip install -r requirements.txt
    python -m streamlit run app/finch_app.py

## Test
    python -m pip install pytest
    python -m pytest -q

## Deploy (only after the owner approves)
Streamlit Community Cloud: new app -> this repository -> main file `app/finch_app.py`. Keep the app **unlisted** (no public gallery);
anyone who has the link can open it. To take it down: delete the app in the Streamlit Cloud dashboard (or make the repository private).

A password-protected variant is kept as git tag `demo-password-v1` (restore with `git checkout demo-password-v1 -- .`). This public version has no login.
