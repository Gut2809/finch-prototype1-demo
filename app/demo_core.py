"""Synthetic data and pure helpers for the FINCH Prototype 1 PUBLIC DEMO.

Everything here is invented. There is no real restaurant, no real CCTV, no real POS record and no real person.
This module never reads a file, never starts a process and never touches the network.
The functions for POS checks and the summary text follow the original Prototype 1 logic.
"""
from __future__ import annotations

import io
import random
from dataclasses import dataclass, field

import pandas as pd

SIM = "SIMULATED"
RESTAURANT = "Sample Noodle House (fictional)"
SAMPLE_DATE = "2026-01-15"          # a made-up day
SEED = 7

CAT_REVIEW, CAT_CANNOT, CAT_EXPERIMENTAL = "needs_review", "cannot_determine", "experimental"
CATEGORY_LABEL = {CAT_REVIEW: "Needs Review (AI unsure)", CAT_CANNOT: "Cannot Determine",
                  CAT_EXPERIMENTAL: "Experimental - not validated"}
STATUSES = ["Not reviewed", "Reviewed - FINCH was right", "Reviewed - FINCH was wrong", "Reviewed - cannot tell from the video"]
NO_BLAME = "This is not a report of a problem, misconduct or poor service. It only means FINCH could not decide."
REASON_TEXT = {
    "not visible in between": ("The table was in use before and after this time, but nobody was visible in between.",
                               "A customer may have stepped away or been hidden behind something."),
    "brief stop": ("Someone stayed at the table zone only briefly (6-20 s of detections).",
                   "This may be a visitor, a staff member or a customer pausing."),
    "standing at edge": ("A person stood still at the edge of the table area for 30 s or more.",
                         "FINCH cannot tell if they were using the table."),
    "low confidence": ("The detector saw a possible person near the table, but with low confidence.",
                       "It may be a person or may be a false detection."),
}

CAMERAS = [
    {"id": "cam8", "name": "Camera 8", "purpose": "Dining area, 10 tables", "configured": True},
    {"id": "cam1", "name": "Camera 1", "purpose": "Cashier counter and waiting area", "configured": False},
]
SAMPLE_RECORDINGS = [
    {"label": "sample_dining_camera_2026-01-15.mp4  (fictional, 9 h)", "camera": "Camera 8"},
    {"label": "sample_cashier_camera_2026-01-15.mp4  (fictional, 7 h)", "camera": "Camera 1"},
]


def hms(s: float) -> str:
    s = int(round(s))
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def clock(base_s: float, video_s: float) -> str:
    return hms((base_s + video_s) % 86400)


# ------------------------------------------------------------------ synthetic CCTV analysis periods
PERIODS = [("busy", 5400, 1200), ("medium", 8400, 1200), ("quiet", 12600, 1200)]   # (name, video start s, length s)
CLOCK_BASE = 10 * 3600                                                              # fictional "10:00:00" at video 0


def _tables(rng, dur, load):
    out = {}
    for t in range(1, 11):
        occ = dur * rng.uniform(*{"busy": (0.55, 0.85), "medium": (0.3, 0.6), "quiet": (0.1, 0.35)}[load])
        rev = dur * rng.uniform(0.01, 0.05)
        cant = dur * rng.uniform(0.0, 0.02)
        out[str(t)] = {"seconds_by_state": {"Occupied": occ, "Needs Review": rev, "Cannot Determine": cant,
                                            "Empty": max(0.0, dur - occ - rev - cant)}}
    return out


def make_runs():
    rng = random.Random(SEED)
    runs = []
    for i, (load, s0, dur) in enumerate(PERIODS, 1):
        runs.append({"id": f"sim_run_{i}", "recording_date": SAMPLE_DATE, "camera": "cam8", "video": None,
                     "start": hms(s0), "end": hms(s0 + dur), "clock_start": clock(CLOCK_BASE, s0), "clock_end": clock(CLOCK_BASE, s0 + dur),
                     "duration_s": dur, "source": f"{SIM} sample ({load} period)", "load": load, "start_s": s0,
                     "tables": _tables(rng, dur, load),
                     "health": {"frames_analysed_in_window": dur * 4, "decode_failures": 0, "frames_flagged_bad": rng.randint(0, 12),
                                "people_detected_per_frame_mean": {"busy": 6.4, "medium": 4.1, "quiet": 1.9}[load]}})
    return runs


def simulated_run(n, start_s, minutes):
    """A run created by the fake 'Start analysis' button. Clearly labelled."""
    rng = random.Random(SEED + 100 + n)
    dur = minutes * 60
    return {"id": f"sim_new_{n}", "recording_date": SAMPLE_DATE, "camera": "cam8", "video": None, "start": hms(start_s), "end": hms(start_s + dur),
            "clock_start": clock(CLOCK_BASE, start_s), "clock_end": clock(CLOCK_BASE, start_s + dur), "duration_s": dur,
            "source": f"{SIM} - created by the demo button, no video was analysed", "load": "medium", "start_s": start_s,
            "tables": _tables(rng, dur, "medium"),
            "health": {"frames_analysed_in_window": dur * 4, "decode_failures": 0, "frames_flagged_bad": 0, "people_detected_per_frame_mean": 3.3}}


def make_events(runs):
    rng = random.Random(SEED + 1)
    ev = []
    for r in runs:
        d = r["duration_s"]
        n_rev = {"busy": 6, "medium": 4, "quiet": 2}.get(r.get("load"), 3)
        specs = [(CAT_REVIEW, 0)] * n_rev + [(CAT_CANNOT, 0)] * 2 + [(CAT_EXPERIMENTAL, 0)] * 2
        for k, (cat, _) in enumerate(specs):
            t = str(rng.randint(1, 10))
            s0 = r["start_s"] + rng.uniform(30, d - 90)
            dur = rng.choice([12, 18, 25, 40, 75])
            base = {"id": f"{r['id']}|{cat}|{k}", "run": r["id"], "camera": "cam8", "recording_date": r["recording_date"], "category": cat,
                    "table": t, "start_video_s": s0, "end_video_s": s0 + dur, "duration_s": dur, "clock": clock(CLOCK_BASE, s0), "video": None}
            if cat == CAT_REVIEW:
                code = rng.choice(list(REASON_TEXT))
                obs, inf = REASON_TEXT[code]
                base.update(type="Table status unclear", title=f"Table {t}: table status unclear", observation=obs, inference=inf,
                            why_flagged=f"Reason: {code}.", limits=NO_BLAME)
            elif cat == CAT_CANNOT:
                base.update(type="Table status unclear", title=f"Table {t}: FINCH cannot determine the table status",
                            observation="The camera picture could not be analysed at this time (unreadable, too dark or bright, or the view moved).",
                            inference="None - FINCH makes no claim beyond what is described.", why_flagged="The picture itself was unusable.",
                            limits=NO_BLAME)
            else:
                base.update(type="Possible delayed table clearing (experimental)", title=f"Table {t}: possible delayed table clearing",
                            observation="Someone was seen at the table zone, then the table looked empty for several minutes (simulated example).",
                            inference=("FINCH inferred that customers left the table at this time. In our manual review of the real prototype, 4 of 4 such "
                                       "estimated departures were staff or manager movements, so this inference is NOT validated."),
                            why_flagged="No person was seen at the table for longer than the experimental threshold after the estimated departure.",
                            limits="FINCH cannot tell staff from customers. A visit does not prove cleaning; no visit does not prove the table was uncleaned. " + NO_BLAME)
            ev.append(base)
    return ev


def events_csv(run, events) -> bytes:
    rows = [{"table": e["table"], "state": CATEGORY_LABEL[e["category"]], "start_video": hms(e["start_video_s"]),
             "duration_s": e["duration_s"], "note": SIM} for e in events if e["run"] == run["id"]]
    return pd.DataFrame(rows).to_csv(index=False).encode("utf-8")


# ------------------------------------------------------------------ schematic "evidence clip" (an animation, not a camera view)
TABLE_POS = {1: (60, 60), 2: (160, 60), 3: (260, 60), 4: (360, 60), 5: (460, 60),
             6: (60, 190), 7: (160, 190), 8: (260, 190), 9: (360, 190), 10: (460, 190)}


def schematic_gif(table: int, seed: int = 0) -> bytes:
    from PIL import Image, ImageDraw
    rng = random.Random(seed * 31 + table)
    frames = []
    tx, ty = TABLE_POS[table]
    px, py = 20.0, 300.0
    for f in range(18):
        im = Image.new("RGB", (560, 330), (246, 243, 238))
        d = ImageDraw.Draw(im)
        for n, (x, y) in TABLE_POS.items():
            col = (255, 214, 0) if n == table else (150, 150, 150)
            d.rectangle([x - 32, y - 24, x + 32, y + 24], outline=col, width=4 if n == table else 2)
            d.text((x - 6, y - 6), str(n), fill=(60, 60, 60))
        px += (tx - px) * 0.12 + rng.uniform(-2, 2)
        py += (ty + 40 - py) * 0.12 + rng.uniform(-2, 2)
        d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(200, 16, 46))
        d.rectangle([0, 0, 560, 22], fill=(0, 0, 0))
        d.text((8, 5), f"{SIM} ILLUSTRATION - NOT a real camera view   |   frame {f + 1}/18", fill=(255, 255, 255))
        d.text((8, 312), "Red dot = an invented person. Yellow outline = the flagged table.", fill=(90, 90, 90))
        frames.append(im)
    buf = io.BytesIO()
    frames[0].save(buf, format="GIF", save_all=True, append_images=frames[1:], duration=250, loop=0)
    return buf.getvalue()


# ------------------------------------------------------------------ synthetic POS (invented numbers)
@dataclass
class PosReport:
    hours: pd.DataFrame
    totals: dict | None
    payment_columns: list
    meta: dict
    notes: list = field(default_factory=list)


@dataclass
class Check:
    name: str
    ok: bool | None
    detail: str
    kind: str = "verified"


@dataclass
class Flag:
    hour: str
    code: str
    text: str


FIELD_HELP = {
    "bills": "Count of bills/tickets (assumed - the real prototype asked the POS provider to confirm).",
    "customers": "Number of people.", "gross": "Gross total before discount.", "discount": "Discounts.",
    "net": "Net total. The exact accounting definition depends on the POS.",
}


def make_pos() -> PosReport:
    rng = random.Random(SEED + 2)
    shape = {10: 0.0, 11: 0.5, 12: 1.0, 13: 0.9, 14: 0.45, 15: 0.35, 16: 0.5, 17: 0.8, 18: 0.95, 19: 0.4}
    rows = []
    for h, k in shape.items():
        customers = int(round(k * rng.uniform(42, 58)))
        bills = int(round(customers / rng.uniform(1.9, 2.4))) if customers else 0
        gross = round(customers * rng.uniform(150, 200), 0)
        disc = round(gross * (0.28 if h == 15 else rng.uniform(0.01, 0.06)), 0)
        svc = round((gross - disc) * 0.10, 0)
        net = round(gross - disc + svc, 0)
        cash = round(net * rng.uniform(0.2, 0.35), 0)
        transfer = round(net * rng.uniform(0.25, 0.4), 0)
        card = net - cash - transfer
        rows.append({"hour": pd.Timestamp(f"{SAMPLE_DATE} {h:02d}:00"), "bills": bills, "customers": customers, "gross": gross, "discount": disc,
                     "net": net, "pay:Cash": cash, "pay:Bank transfer": transfer, "pay:Card": card})
    df = pd.DataFrame(rows).sort_values("hour").reset_index(drop=True)
    pays = ["Cash", "Bank transfer", "Card"]
    totals = {k: float(df[k].sum()) for k in ["bills", "customers", "gross", "discount", "net"]}
    totals["payments"] = {n: float(df[f"pay:{n}"].sum()) for n in pays}
    return PosReport(df, totals, pays, {"file": "sample_hourly_sales_2026-01-15 (synthetic).xlsx"},
                     [f"{SIM} numbers. No real sales data is used anywhere in this demo."])


def validate(rep: PosReport, tol: float = 0.01) -> list:
    df, out = rep.hours, []
    out.append(Check("Hour rows read", True, f"{len(df)} hourly rows ({df.hour.min():%H:%M} to {df.hour.max():%H:%M})."))
    days = df.hour.dt.date.nunique()
    out.append(Check("Single day", days == 1, f"{days} calendar day(s) in the file."))
    out.append(Check("No missing hours inside the opening span", True, "All hours present."))
    bad = [k for k in ["bills", "customers", "gross", "discount", "net"] if abs(float(df[k].sum()) - rep.totals[k]) > tol]
    out.append(Check("Totals row equals the sum of the hourly rows", not bad, "Every column matches." if not bad else "Different in: " + ", ".join(bad)))
    pay = df[[f"pay:{n}" for n in rep.payment_columns]].sum(axis=1)
    diff = (pay - df.net).abs()
    out.append(Check("Payments add up to net total (per hour)", bool((diff <= 1.0).all()),
                     f"Largest hourly difference {diff.max():.2f}. Depends on how a POS defines 'net' and payment columns.", "hypothesis"))
    d2 = (df.gross - df.discount - df.net).abs()
    out.append(Check("Gross - discount = net (per hour)", bool((d2 <= 1.0).all()),
                     f"Largest hourly difference {d2.max():.2f}. Service charge, VAT and rounding may explain differences.", "hypothesis"))
    return out


def flags(rep: PosReport, high_discount_share: float = 0.15) -> list:
    out = []
    for _, r in rep.hours.iterrows():
        h = f"{r.hour:%H:%M}"
        if r.net == 0:
            out.append(Flag(h, "zero_net", f"{h}: net sales are zero in this hour (possibly a quiet hour or a reporting gap)."))
        if r.gross > 0 and r.discount / r.gross >= high_discount_share:
            out.append(Flag(h, "high_discount", f"{h}: discounts are {100 * r.discount / r.gross:.0f}% of gross sales "
                                                f"(review pointer at {100 * high_discount_share:.0f}%; not evidence of a problem)."))
    return out


def summarize(rep: PosReport) -> dict:
    df = rep.hours
    net, cust, bills = float(df.net.sum()), float(df.customers.sum()), float(df.bills.sum())
    peak, peak_c = df.loc[df.net.idxmax()], df.loc[df.customers.idxmax()]
    return {"net_total": net, "gross_total": float(df.gross.sum()), "discount_total": float(df.discount.sum()), "customers_total": cust,
            "bills_total": bills, "discount_share": float(df.discount.sum() / df.gross.sum()),
            "peak_sales_hour": f"{peak.hour:%H:%M}", "peak_customers_hour": f"{peak_c.hour:%H:%M}", "peak_customers": float(peak_c.customers),
            "first_hour": f"{df.hour.min():%H:%M}", "last_hour": f"{df.hour.max():%H:%M}", "date": f"{df.hour.min():%d %b %Y}"}


# ------------------------------------------------------------------ management summary (same structure as Prototype 1)
FIXED_LIMITS = [
    "THIS IS A SIMULATED DEMONSTRATION. All numbers, events and sales are invented.",
    "The real FINCH prototype was configured and tested only on one real restaurant. It has not been validated on other restaurants or cameras.",
    "Table-occupancy results in the real prototype come from small sampled checks, not a full accuracy study.",
    "The delayed-table-clearing check is experimental: in the real manual review it mistook staff or manager movements for customer departures.",
    "FINCH cannot tell staff from customers and does not identify anyone.",
    "Hourly sales data cannot be matched to individual CCTV events. The two sections are shown side by side only.",
]


def build_summary(date, runs, events, status_counts, pos_summary, pos_flags, pos_checks, extra_limits=()):
    L = [f"# {RESTAURANT} - FINCH management summary", f"**{SIM} DEMO.** Date of (fictional) recordings: {date}", "", "## 1. Footage analysed"]
    total = sum(r["duration_s"] for r in runs)
    L.append(f"FINCH analysed **{len(runs)} period(s)** from the dining-area camera, **{total / 60:.0f} minutes** in total.")
    L.append(f"That is about {100 * total / (9 * 3600):.0f}% of the 9.0-hour (fictional) recording. Findings below describe only the analysed periods.")
    for r in runs:
        L.append(f"- Video {r['start']} to {r['end']} (about CCTV clock {r['clock_start']} to {r['clock_end']})")
    L += ["", "## 2. What the cameras showed (Needs Review)"]
    n = {c: sum(e["category"] == c for e in events) for c in CATEGORY_LABEL}
    L.append(f"- **{n[CAT_REVIEW]}** moments where FINCH was unsure about a table's status (it only means a person should look; it is not a problem report).")
    L.append(f"- **{n[CAT_CANNOT]}** moments FINCH could not judge at all (unusable picture).")
    L.append(f"- **{n[CAT_EXPERIMENTAL]}** experimental delayed-clearing alerts (not validated; see limitations).")
    done = sum(v for k, v in status_counts.items() if k != STATUSES[0])
    L.append(f"- A person has reviewed **{done}** of {sum(status_counts.values())} items so far.")
    L += ["", "## 3. Sales highlights (hourly POS report)"]
    s = pos_summary
    L += [f"- Net sales for {s['date']}: **{s['net_total']:,.0f}** from {s['customers_total']:.0f} customers and {s['bills_total']:.0f} bills ({SIM}).",
          f"- Busiest hour by net sales: **{s['peak_sales_hour']}**. Most customers: **{s['peak_customers_hour']}** ({s['peak_customers']:.0f}).",
          f"- Discounts were {100 * s['discount_share']:.1f}% of gross sales."]
    if pos_flags:
        L.append("- Hours worth a look (review pointers only, not evidence of a problem):")
        L += [f"  - {f.text}" for f in pos_flags]
    L.append("- This is one day of data, so FINCH cannot say what a normal hour looks like.")
    L += ["", "## 4. Limitations and missing information"] + [f"- {x}" for x in list(FIXED_LIMITS) + list(extra_limits)]
    return "\n".join(L) + "\n"
