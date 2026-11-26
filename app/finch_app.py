"""FINCH Prototype 1 - password gate. Entry point for hosting:  app/finch_app.py

Before the correct password is entered, NOTHING from the dashboard is imported or run, so no dashboard content or data exists in the page.
After login the original Prototype 1 dashboard (prototype_dashboard.py) runs unchanged.
The password comes from hosted secrets (st.secrets) or the FINCH_DEMO_PASSWORD(_HASH) environment variables. It is never in the code.
"""
import os
import runpy
import time

import streamlit as st

import auth

st.set_page_config(page_title="FINCH Prototype 1 - simulated demo", page_icon="\U0001F426", layout="wide")
DASHBOARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prototype_dashboard.py")


@st.cache_resource
def limiter():
    return auth.GlobalLimiter()


def configured():
    """(password, password_hash) from hosted secrets or environment; (None, None) if not set up."""
    pw = ph = None
    try:
        pw, ph = st.secrets.get("password"), st.secrets.get("password_hash")
    except Exception:
        pass
    return (pw or os.environ.get("FINCH_DEMO_PASSWORD")), (ph or os.environ.get("FINCH_DEMO_PASSWORD_HASH"))


def login_screen():
    st.markdown("""<style>
    [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {display:none}
    .stApp {background:#F6F3EE}
    .login-card {max-width:430px;margin:8vh auto 0 auto;background:#FFFFFF;border-radius:14px;border-top:6px solid #C8102E;
                 padding:26px 30px 8px 30px;box-shadow:0 4px 22px rgba(0,0,0,.08)}
    .login-card h1 {color:#C8102E;margin:0 0 2px 0;letter-spacing:.04em}
    .login-sub {color:#555;margin-bottom:14px}
    .login-tag {display:inline-block;background:#FFF1CC;color:#7A4B00;border-radius:12px;padding:2px 10px;font-size:.8rem;font-weight:600}
    </style>""", unsafe_allow_html=True)
    cols = st.columns([1, 1.4, 1])
    with cols[1]:
        st.markdown('<div class="login-card"><h1>FINCH</h1><div class="login-sub">Restaurant operations monitor &middot; Prototype 1</div>'
                    '<span class="login-tag">SIMULATED DATA ONLY</span><p style="margin-top:12px;color:#444">This demo is password protected. '
                    'It shows invented data; no real restaurant, CCTV or sales information is used.</p></div>', unsafe_allow_html=True)
        pw, ph = configured()
        if not (pw or ph):
            st.error("Sign-in is not available right now.")
            return
        fails = st.session_state.get("_fails", 0)
        wait = max(auth.session_wait(fails) - int(time.time() - st.session_state.get("_last_fail", 0)), limiter().wait_s())
        with st.form("login", clear_on_submit=True):
            cand = st.text_input("Password", type="password", autocomplete="off")
            go = st.form_submit_button("Enter", type="primary", width="stretch")
        if go:
            if wait > 0:
                st.warning(f"Too many attempts. Please wait about {wait} seconds and try again.")
            elif auth.verify(cand, pw, ph):
                st.session_state["_auth"] = True
                st.session_state["_fails"] = 0
                st.rerun()
            else:
                time.sleep(1.0)
                st.session_state["_fails"] = fails + 1
                st.session_state["_last_fail"] = time.time()
                limiter().record_fail()
                st.error("Incorrect password.")


if st.session_state.get("_auth") is True:
    runpy.run_path(DASHBOARD)
    with st.sidebar:
        if st.button("Log out", width="stretch"):
            st.session_state.clear()
            st.cache_data.clear()
            st.rerun()
else:
    login_screen()
