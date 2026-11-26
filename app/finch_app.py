"""FINCH Prototype 1 - PUBLIC DEMO with SYNTHETIC data only.

Same five pages and navigation as the original Prototype 1 dashboard. Nothing here reads a local file, accepts an upload,
starts a process or connects to a camera. All restaurant data are invented and labelled SIMULATED.
"""
import time
import zlib

import pandas as pd
import streamlit as st

import demo_core as dc

RED = "#C8102E"
st.set_page_config(page_title="FINCH Prototype 1 - simulated demo", page_icon="\U0001F426", layout="wide")
st.markdown("""<style>
.finch-badge {display:inline-block;padding:2px 10px;border-radius:12px;font-size:0.8rem;font-weight:600;margin-right:6px}
.b-working {background:#DFF3E3;color:#14532D} .b-exp {background:#FFF1CC;color:#7A4B00}
.b-none {background:#E8E8E8;color:#444} .b-cannot {background:#E4E7F4;color:#233076} .b-review {background:#FDE3E6;color:#8A0F22}
.sim-banner {background:#FFF1CC;border:1px solid #E0B341;color:#5A3B00;padding:6px 12px;border-radius:6px;font-weight:600;margin-bottom:10px}
.block-container {padding-top:1.4rem}
h1,h2,h3 {letter-spacing:-0.01em}
</style>""", unsafe_allow_html=True)


def badge(text, kind):
    return f'<span class="finch-badge b-{kind}">{text}</span>'


def sim_banner():
    st.markdown('<div class="sim-banner">SIMULATED DEMO - every restaurant, video, sale and event on this site is invented. '
                'No real CCTV or sales data is used.</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ state (per visitor, in memory only)
if "runs" not in st.session_state:
    st.session_state.runs = dc.make_runs()
    st.session_state.status = {}
    st.session_state.new_n = 0


def runs():
    return st.session_state.runs


def all_events(min_review_s=0.0):
    ev = dc.make_events([r for r in runs() if not r["id"].startswith("sim_new")])
    ev += dc.make_events([r for r in runs() if r["id"].startswith("sim_new")])
    return [e for e in ev if e["category"] != dc.CAT_REVIEW or e["duration_s"] >= min_review_s]


def get_status(eid):
    return st.session_state.status.get(eid, {"status": dc.STATUSES[0], "note": ""})


def counts(ids):
    c = {s: 0 for s in dc.STATUSES}
    for i in ids:
        c[get_status(i)["status"]] += 1
    return c


# ------------------------------------------------------------------ 1. overview
def page_overview():
    st.title("FINCH")
    st.caption("AI-assisted review of restaurant CCTV and hourly sales  ·  prototype 1")
    sim_banner()
    c = st.columns([3, 2])
    with c[0]:
        st.subheader(f"{dc.RESTAURANT} - first pilot restaurant")
        st.info("FINCH is a prototype. It points a person to moments worth reviewing. It does not judge staff or customers, "
                "and it does not identify anyone.")
    rr, ev = runs(), all_events(10)
    m = st.columns(4)
    m[0].metric("Cameras set up", f"{sum(c['configured'] for c in dc.CAMERAS)} of {len(dc.CAMERAS)}")
    m[1].metric("Periods analysed", len(rr))
    m[2].metric("Minutes of footage analysed", f"{sum(r['duration_s'] for r in rr) / 60:.0f}")
    m[3].metric("Items to review", sum(e["category"] != dc.CAT_CANNOT for e in ev))
    st.markdown("#### Camera views")
    st.dataframe(pd.DataFrame([{"Camera": c["name"], "What it shows": c["purpose"],
                                "Status": "Ready: zones saved" if c["configured"] else "Zones not configured yet"} for c in dc.CAMERAS]),
                 hide_index=True, width="stretch")
    st.markdown("#### What works today")
    st.markdown(badge("Working", "working") + "**Table occupancy** (Camera 8): Occupied, Empty, Needs Review, Cannot Determine, with timestamps. "
                "In the real prototype this was checked on two small samples (239 of 239 and 232 of 235 definite answers correct). "
                "These are preliminary checks, not proof of overall accuracy.", unsafe_allow_html=True)
    st.markdown(badge("Working", "working") + "**Hourly sales import** from a POS Excel report, with simple file checks and review pointers "
                "(tested on one day of real data in the real prototype; this demo uses invented numbers).", unsafe_allow_html=True)
    st.markdown(badge("Experimental", "exp") + "**Possible delayed table clearing.** Not validated. In our manual review, 4 of 4 estimated "
                "customer departures were actually staff or manager movements.", unsafe_allow_html=True)
    st.markdown(badge("Investigating", "none") + "**Cashier camera alert** (Camera 1). Zones are not mapped yet, so nothing is detected from this camera.",
                unsafe_allow_html=True)
    st.markdown("#### Analysed recording periods")
    st.dataframe(pd.DataFrame([{"Recording date": r["recording_date"], "Camera": "Camera 8", "Video time": f"{r['start']} - {r['end']}",
                                "About CCTV clock": f"{r['clock_start']} - {r['clock_end']}", "Minutes": round(r["duration_s"] / 60),
                                "How it was made": r["source"]} for r in rr]), hide_index=True, width="stretch")
    cnt = {k: sum(e["category"] == k for e in ev) for k in dc.CATEGORY_LABEL}
    st.markdown("#### Review items (events of 10 s or longer)")
    k = st.columns(3)
    for col, key in zip(k, dc.CATEGORY_LABEL):
        col.metric(dc.CATEGORY_LABEL[key], cnt[key])
    st.caption("Normal table occupancy is never counted as a problem. Needs Review only means FINCH could not decide.")


# ------------------------------------------------------------------ 2. cctv analysis
def page_analysis():
    st.header("CCTV Analysis")
    sim_banner()
    t1, t2 = st.tabs(["Start a new analysis", "Results"])
    with t1:
        st.radio("Where is the recording?", ["A file already on this computer (recommended for big files)", "Upload a file"], horizontal=False)
        st.caption("In this public demo no real file can be selected or uploaded. Two fictional recordings are listed instead.")
        choice = st.selectbox("Known recordings", [r["label"] for r in dc.SAMPLE_RECORDINGS])
        rec = next(r for r in dc.SAMPLE_RECORDINGS if r["label"] == choice)
        st.success("Valid video: 2304x1296, 20 frames/s (fictional).")
        names = [c["name"] for c in dc.CAMERAS]
        cam = st.selectbox("Which camera made this recording?", names, index=names.index(rec["camera"]))
        st.date_input("Recording date", value=pd.Timestamp(dc.SAMPLE_DATE).date())
        if cam == "Camera 1":
            st.warning("**Camera 1 has no saved monitoring zones yet**, so FINCH cannot analyse it. Its zones (for example service counter, "
                       "waiting area, walkway) must be drawn and checked first. FINCH will not reuse another camera's table layout.")
        else:
            st.radio("Choose the time range by", ["CCTV clock time", "Position in the video"], horizontal=True)
            c1, c2 = st.columns(2)
            start = c1.text_input("Start at CCTV clock time (HH:MM:SS)", value="12:00:00")
            mins = c2.slider("How many minutes to analyse", 1, 60, 5)
            st.caption(f"About {max(1, round(mins * 0.8 + 1))} minutes of computing time in the real prototype. In this demo the run is simulated and takes a few seconds.")
            st.checkbox("Also run the experimental delayed-clearing check (not validated)", value=False)
            if st.button("Start analysis", type="primary"):
                try:
                    h, m_, s = (int(x) for x in start.split(":"))
                    start_s = max(0, h * 3600 + m_ * 60 + s - dc.CLOCK_BASE)
                except ValueError:
                    st.error("Could not read the start time. Use HH:MM:SS.")
                    return
                bar = st.progress(0.0, text="SIMULATED analysis starting")
                for i in range(1, 11):
                    time.sleep(0.25)
                    bar.progress(i / 10, text=f"SIMULATED analysis - {i * 10}% (no video is being processed)")
                st.session_state.new_n += 1
                st.session_state.runs.append(dc.simulated_run(st.session_state.new_n, start_s, mins))
                st.success("Finished (SIMULATED). Open the **Results** tab or **Needs Review**.")
    with t2:
        rr = runs()
        labels = {f"{r['recording_date']}  video {r['start']}-{r['end']}  ({r['id']})": r for r in rr}
        pick = labels[st.selectbox("Choose an analysis", list(labels))]
        st.caption(f"Source: {pick['source']}.")
        order = ["Occupied", "Empty", "Needs Review", "Cannot Determine"]
        df = pd.DataFrame({f"Table {k}": {s: v["seconds_by_state"].get(s, 0) / 60 for s in order} for k, v in pick["tables"].items()}).T
        st.markdown("**Minutes in each status, per table**")
        st.bar_chart(df, stack=True, height=330)
        h = pick["health"]
        st.markdown("**Camera health in this period**")
        st.write(f"{h['frames_analysed_in_window']} frames analysed, {h['decode_failures']} unreadable, "
                 f"{h['frames_flagged_bad']} flagged as unusable. Average people seen per frame: {h['people_detected_per_frame_mean']}.")
        st.download_button("Download events (CSV)", dc.events_csv(pick, all_events()), file_name=f"{pick['id']}_events.csv")


# ------------------------------------------------------------------ 3. needs review
def event_card(e, key):
    cur = get_status(e["id"])
    kind = {"needs_review": "review", "cannot_determine": "cannot", "experimental": "exp"}[e["category"]]
    when = f"video {dc.hms(e['start_video_s'])}  ·  CCTV clock about {e['clock']}"
    with st.expander(f"{e['title']}   -   {when}   -   {cur['status']}"):
        st.markdown(badge(dc.CATEGORY_LABEL[e["category"]], kind) + badge(f"Camera 8  ·  {e['recording_date']}", "none") + badge("SIMULATED", "exp"),
                    unsafe_allow_html=True)
        st.markdown(f"**What FINCH directly observed:** {e['observation']}")
        st.markdown(f"**What FINCH only infers (unverified):** {e['inference']}")
        st.markdown(f"**Why it was flagged:** {e['why_flagged']}")
        st.caption(e["limits"])
        if st.button("Show the video evidence", key=f"clip_{key}"):
            st.image(dc.schematic_gif(int(e["table"]), zlib.crc32(e["id"].encode()) % 1000))
            st.caption("SIMULATED schematic animation. The real prototype cuts a 45-second clip of the actual footage on the owner's own computer; "
                       "this public demo never shows real footage.")
        status = st.selectbox("Review status (set by a person)", dc.STATUSES, index=dc.STATUSES.index(cur["status"]), key=f"st_{key}")
        note = st.text_input("Note (optional)", value=cur["note"], key=f"nt_{key}", max_chars=200)
        if st.button("Save review", key=f"sv_{key}"):
            st.session_state.status[e["id"]] = {"status": status, "note": note}
            st.success("Saved (kept only in your browser session).")
            st.rerun()


def page_review():
    st.header("Needs Review")
    sim_banner()
    st.write("Moments where a person should take a look. **None of these is a report of a problem, misconduct or poor service.**")
    c = st.columns(3)
    min_s = c[0].slider("Hide unclear moments shorter than (seconds)", 0, 60, 10)
    rr = runs()
    runs_by = {f"{r['recording_date']}  video {r['start']}-{r['end']}": r["id"] for r in rr}
    sel = c[1].multiselect("Analysis period(s)", list(runs_by), default=list(runs_by))
    tabs_f = c[2].text_input("Only table number (optional)", "", max_chars=3)
    ev = [e for e in all_events(min_s) if e["run"] in [runs_by[s] for s in sel] and (not tabs_f or e["table"] == tabs_f.strip())]
    ev.sort(key=lambda e: e["start_video_s"])
    groups = {k: [e for e in ev if e["category"] == k] for k in dc.CATEGORY_LABEL}
    tabs = st.tabs([f"{dc.CATEGORY_LABEL[k]} ({len(groups[k])})" for k in dc.CATEGORY_LABEL])
    for t, k in zip(tabs, dc.CATEGORY_LABEL):
        with t:
            if k == dc.CAT_EXPERIMENTAL:
                st.warning("Experimental and NOT validated. In our review, every estimated customer departure turned out to be a staff or manager "
                           "movement. Treat these only as possible leads to check on the video.")
            if k == dc.CAT_CANNOT:
                st.info("FINCH could not analyse the picture at these moments, so it makes no claim.")
            if not groups[k]:
                st.write("Nothing in this category for the chosen filters.")
            for i, e in enumerate(groups[k][:30]):
                event_card(e, f"{k}{i}")


# ------------------------------------------------------------------ 4. pos
@st.cache_data(show_spinner=False)
def load_pos():
    rep = dc.make_pos()
    return rep, dc.validate(rep), dc.flags(rep, 0.15), dc.summarize(rep)


def page_pos():
    st.header("POS Insights")
    sim_banner()
    st.caption("Hourly sales report imported from Excel. In the real prototype, reading and calculations happen on the owner's computer.")
    with st.expander("Import an Excel report"):
        st.info("Importing is switched off in this public demo, so nobody can upload real sales data. A synthetic report is loaded below.")
    rep, checks, fl, s = load_pos()
    st.selectbox("Report", [rep.meta["file"]])
    k = st.columns(5)
    k[0].metric("Net sales", f"{s['net_total']:,.0f}")
    k[1].metric("Customers", f"{s['customers_total']:,.0f}")
    k[2].metric("Bills", f"{s['bills_total']:,.0f}")
    k[3].metric("Discounts", f"{s['discount_total']:,.0f}", f"{100 * s['discount_share']:.1f}% of gross", delta_color="off")
    k[4].metric("Busiest hour (sales)", s["peak_sales_hour"])
    st.caption(f"Date {s['date']} (fictional), hours {s['first_hour']}-{s['last_hour']}. Invented amounts; no currency.")
    df = rep.hours.copy()
    df["Hour"] = df.hour.dt.strftime("%H:%M")
    g = st.columns(2)
    with g[0]:
        st.markdown("**Net sales by hour**")
        st.bar_chart(df.set_index("Hour")["net"], color=RED, height=260)
    with g[1]:
        st.markdown("**Customers by hour**")
        st.bar_chart(df.set_index("Hour")["customers"], color="#555555", height=260)
    g = st.columns(2)
    with g[0]:
        st.markdown("**Bills by hour**")
        st.bar_chart(df.set_index("Hour")["bills"], color="#8A6D3B", height=240)
    with g[1]:
        st.markdown("**Discounts by hour**")
        st.bar_chart(df.set_index("Hour")["discount"], color="#2F6F8F", height=240)
    pay = {n: float(df[f"pay:{n}"].sum()) for n in rep.payment_columns}
    st.markdown("**How customers paid (whole day)**")
    st.bar_chart(pd.Series(pay), height=220)
    st.markdown("#### Review pointers")
    for x in fl:
        st.markdown("- " + x.text)
    st.caption("These are factual pointers, not findings. A high discount or a zero-sales hour can have ordinary explanations "
               "(a promotion, an hour before opening, a reporting gap). With one day of data FINCH cannot learn what a normal hour looks like.")
    st.markdown("#### File checks")
    for c in checks:
        icon = {True: "✅", False: "⚠️", None: "➖"}[c.ok]
        tag = " (depends on the POS definition)" if c.kind == "hypothesis" else ""
        st.markdown(f"{icon} **{c.name}**{tag}: {c.detail}")
    for n in rep.notes:
        st.markdown(f"ℹ️ {n}")
    with st.expander("What the columns mean"):
        for txt in dc.FIELD_HELP.values():
            st.markdown(f"- {txt}")
    with st.expander("Hourly table"):
        show = df[["Hour", "bills", "customers", "gross", "discount", "net"]].rename(
            columns={"bills": "Bills (assumed)", "customers": "Customers", "gross": "Gross", "discount": "Discount", "net": "Net"})
        st.dataframe(show, hide_index=True, width="stretch")


# ------------------------------------------------------------------ 5. management summary
def page_summary():
    st.header("Management Summary")
    sim_banner()
    d = st.selectbox("Recording date", [dc.SAMPLE_DATE])
    ev = all_events(10)
    rep, checks, fl, s = load_pos()
    md = dc.build_summary(d, runs(), ev, counts([e["id"] for e in ev]), s, fl, checks,
                          ["Camera 1 (cashier) is not analysed yet: its zones are not mapped."])
    st.markdown(md)
    st.download_button("Download this summary (Markdown)", md.encode("utf-8"), file_name=f"finch_demo_summary_{d}.md")


# ------------------------------------------------------------------ shell
PAGES = {"Overview": page_overview, "CCTV Analysis": page_analysis, "Needs Review": page_review,
         "POS Insights": page_pos, "Management Summary": page_summary}
with st.sidebar:
    st.markdown("## FINCH")
    st.caption("Restaurant operations monitor · prototype 1 · SIMULATED DEMO")
    page = st.radio("Go to", list(PAGES), label_visibility="collapsed")
    st.divider()
    st.caption(f"Restaurant: **{dc.RESTAURANT}**\n\nAll data are invented. Nothing is uploaded or stored; your changes disappear when you close the page.")
PAGES[page]()
