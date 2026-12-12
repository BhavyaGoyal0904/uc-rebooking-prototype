"""
"Your booking, your choice": a clickable prototype of a feature for a home-services app (Urban Company).

What it shows (the solution from the discovery work):
  1. Backup slot while booking
  2. Live ETA + "What would you like?" when the professional is late or the slot can't be kept
  3. Happy Check after the job (day 0, day 7)
  4. My Home: a personal care plan with reminders the user can save to their own calendar (the real task)

Safety rules (from the brief): this prototype never books a service, never messages Urban Company or a professional,
never touches anyone's account, and never scrapes Urban Company. Bookings, professionals and delays are SIMULATED.
The care plan and the "something's not right" helper work only from what the user types here.

AI: optional. Put a free MISTRAL_API_KEY (or GROQ_API_KEY) in Streamlit Secrets / environment. Without it, rule-based text is used.
Run locally:  streamlit run app.py
"""

from __future__ import annotations

import datetime as dt
import json
import os
import uuid

import requests
import streamlit as st

st.set_page_config(page_title="Your Booking, Your Choice", page_icon="🏠", layout="centered")

# ------------------------------------------------------------------ look & feel
st.markdown("""
<style>
/* phone frame */
.stApp {background:#111;}
header[data-testid="stHeader"] {background:transparent;}
.block-container {max-width: 410px; background:#fff; color:#1b1b1f; border:11px solid #2a2a2e; border-radius:46px;
  padding:0 1.05rem 1.6rem !important; margin:1.2rem auto 2rem; box-shadow:0 0 0 2px #555, 0 20px 60px rgba(0,0,0,.6);
  overflow:hidden; min-height:820px;}
.block-container p, .block-container label, .block-container span, .block-container div {color:#1b1b1f;}
/* purple header */
.hero {margin:0 -1.05rem .9rem; padding:1.4rem 1.2rem 1.1rem; border-radius:0 0 26px 26px;
  background:linear-gradient(160deg,#3b1586 0%,#5b21b6 55%,#7c3aed 100%);}
.hero * {color:#fff !important;}
.hero .t {font-size:1.35rem; font-weight:800; line-height:1.2;}
.hero .s {font-size:.86rem; opacity:.85; margin-top:.15rem;}
.hero .tag {display:inline-block; font-size:.66rem; font-weight:800; letter-spacing:.08em; padding:.1rem .5rem;
  border-radius:8px; background:rgba(255,255,255,.18); margin-bottom:.45rem;}
.search {background:#fff; border-radius:12px; padding:.6rem .8rem; margin-top:.8rem; font-size:.9rem; color:#8a8a8a !important;}
.search * {color:#8a8a8a !important;}
/* promo cards */
.promos {display:flex; gap:.5rem; overflow-x:auto; margin:.2rem 0 .8rem;}
.promo {flex:0 0 46%; border-radius:14px; padding:.55rem .7rem; min-height:72px; display:flex; flex-direction:column;
  justify-content:space-between;}
.promo * {color:#fff !important;}
.promo .b {display:inline-block; background:#fff; color:#1b1b1f !important; font-size:.66rem; font-weight:800;
  padding:.05rem .4rem; border-radius:6px; width:max-content;}
.promo .n {font-weight:750; font-size:.88rem; line-height:1.2;}
/* service tiles = buttons whose key starts with tile_ */
[class*="st-key-tile_"] button {height:92px; background:#f3f3f6 !important; border:none !important; border-radius:16px;
  white-space:normal; line-height:1.25; font-size:.78rem; padding:.3rem;}
[class*="st-key-tile_"] button p, [class*="st-key-smart_"] button p {font-size:1.8rem !important; line-height:1 !important;}
[class*="st-key-tile_"] button:hover {background:#ece6fb !important;}
[data-testid="stHorizontalBlock"] {flex-wrap:nowrap !important; gap:.5rem !important;}
[data-testid="stColumn"] {min-width:0 !important; flex:1 1 0 !important; width:auto !important;}
[class*="st-key-tile_"], [class*="st-key-tile_"] > div, [class*="st-key-tile_"] .stButton, [class*="st-key-tile_"] button,
[class*="st-key-smart_"], [class*="st-key-smart_"] > div, [class*="st-key-smart_"] .stButton, [class*="st-key-smart_"] button,
.st-key-hcta, .st-key-hcta > div, .st-key-hcta .stButton, .st-key-hcta button {width:100% !important; max-width:100% !important;}
.hero {margin-top:-1.2rem !important;}
.sec {font-size:1.05rem; font-weight:800; margin:.9rem 0 .3rem;}
.card {border:1px solid rgba(128,128,128,.25); border-radius:16px; padding:.8rem 1rem; margin:.5rem 0;}
.soft {background:#f4effd; border:none;}
.warn {background:#fff4e0; border:none;}
.ok {background:#e6f6f0; border:none;}
.muted {color:#7a7a82 !important; font-size:.8rem; line-height:1.4;}
.muted * {color:#7a7a82 !important;}
.big {font-size:1.08rem; font-weight:750; line-height:1.35;}
.pro {display:flex; gap:.7rem; align-items:center;}
.avatar {width:46px; height:46px; border-radius:50%; background:#ede7fb; display:flex; align-items:center;
  justify-content:center; font-size:1.4rem; flex:none;}
.tl {border-left:3px solid #6d28d9; padding:.1rem 0 .1rem .7rem; margin:.25rem 0; font-size:.9rem;}
.tl.dim {border-color: rgba(128,128,128,.35); color:#8a8a8a !important;}
div.stButton > button, div.stDownloadButton > button {width:100%; border-radius:12px;}
div.stButton > button[kind="primary"], div.stDownloadButton > button[kind="primary"] {background:#5b21b6; border-color:#5b21b6;}
div.stButton > button[kind="primary"] p, div.stDownloadButton > button[kind="primary"] p {color:#fff !important;}
[data-testid="stProgress"] > div > div > div > div {background:#6d28d9;}
/* ---- home screen (styled after a common home-services app layout) ---- */
.st-key-hhero {background:radial-gradient(120% 60% at 50% 62%,rgba(244,114,182,.35),transparent 70%),linear-gradient(170deg,#3b0a3f 0%,#6b1458 45%,#9d1d6b 100%);
  margin:-1.2rem -1.05rem .7rem !important; width:calc(100% + 2.1rem) !important; min-width:calc(100% + 2.1rem) !important; max-width:none !important; padding:.4rem 1.05rem 1rem;
  border-radius:0 0 28px 28px; gap:.55rem !important;}
.hh * {color:#fff !important;}
.ht {font-size:1.45rem; font-weight:800; line-height:1.15;}
.ha {font-size:.9rem; opacity:.88; margin-top:.15rem; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.st-key-hhero [data-testid="stTextInput"] div[data-baseweb="input"] {background:#fff !important; border:none !important;
  border-radius:12px !important; height:48px;}
.st-key-hhero [data-testid="stTextInput"] input {background:#fff !important; color:#1b1b1f !important; font-size:.95rem;}
.banner {text-align:center; padding:.6rem 0 .1rem;}
.banner .bt {font-family:Georgia,'Times New Roman',serif; font-weight:700; letter-spacing:.13em; font-size:.95rem; white-space:nowrap;
  color:#fcd34d !important; text-shadow:0 0 10px rgba(252,211,77,.45);}
.banner .bs {font-size:.86rem; opacity:.92; margin-top:.35rem;}
.st-key-hcta button {background:#fff !important; border:none !important; border-radius:12px !important; height:50px;}
.st-key-hcta button p {color:#1b1b1f !important; font-weight:800 !important; font-size:.95rem !important;}
.promos {display:flex; gap:.55rem; overflow-x:auto; margin:.1rem -1.05rem .9rem 0; padding-right:1rem; scrollbar-width:none;}
.promo {flex:0 0 31% !important; min-height:84px !important; border-radius:14px; padding:.55rem .6rem !important;}
.promo .n {font-size:.86rem !important; font-weight:800 !important;}
.eta {text-align:center; font-size:.72rem; font-weight:800; color:#0f7a4f !important; height:1.05rem; margin-bottom:-.35rem;}
.cap {text-align:center; font-size:.74rem; line-height:1.25; color:#2a2a2e !important; margin-top:-.75rem;
  min-height:2.6rem; word-break:break-word;}
[class*="st-key-tile_"] button {height:70px !important; background:#f2f2f2 !important; border-radius:14px !important;}
[class*="st-key-tile_"] button [data-testid="stIconMaterial"],
[class*="st-key-smart_"] button [data-testid="stIconMaterial"] {font-size:1.7rem !important; color:#2a2a2e !important;}
[class*="st-key-smart_"] button {height:70px; background:#fff !important; border:1.5px solid #e3e3e6 !important;
  border-radius:14px !important;}
.sec2 {font-size:1.2rem; font-weight:800; margin-top:.9rem;}
.st-key-fab {margin-left:auto !important; width:60px !important;}
.st-key-fab button {width:56px !important; height:56px; border-radius:50% !important; border:2px solid #fff !important;
  background:radial-gradient(circle at 30% 25%,#9a9a9a,#2a2a2e 55%,#000) !important;
  box-shadow:0 6px 18px rgba(0,0,0,.35);}
.st-key-fab button p, .st-key-fab button [data-testid="stIconMaterial"] {color:#fff !important; font-size:1.7rem !important; line-height:1 !important;}
.promo .top {display:flex; justify-content:space-between; align-items:flex-start;}
.promo .e {font-size:1.9rem; line-height:1; filter:drop-shadow(0 2px 4px rgba(0,0,0,.25));}
/* feature cards: 2x2 grid, no sideways scrolling needed */
.promos {display:grid !important; grid-template-columns:1fr 1fr; gap:.55rem; overflow:visible !important; margin:.1rem 0 .9rem !important; padding:0 !important;}
.promo {min-height:78px !important;}
/* let the phone frame grow with its content so the page always scrolls to the end */
.block-container {height:auto !important; flex:0 0 auto !important; overflow:clip !important;}
/* ---- live ETA card ---- */
.eta-card {background:#fff; border:1px solid #e6e1f5; border-radius:18px; padding:.8rem; margin:.5rem 0;
  box-shadow:0 4px 14px rgba(76,29,149,.08);}
.eta-top {display:flex; justify-content:space-between; align-items:center; gap:.5rem; margin-bottom:.6rem;}
.eta-min {font-size:1.6rem; font-weight:800; line-height:1; color:#1b1b1f !important;}
.eta-sub {font-size:.78rem; color:#7a7a82 !important;}
.eta-pill {color:#fff !important; font-size:.72rem; font-weight:700; padding:.3rem .55rem; border-radius:999px; text-align:right;}
.map {position:relative; border-radius:14px; overflow:hidden; height:150px;}
.map svg {width:100%; height:150px; display:block;}
.map-tag {position:absolute; left:8px; bottom:8px; background:rgba(255,255,255,.92); font-size:.68rem; font-weight:700;
  padding:.15rem .45rem; border-radius:8px; color:#4c1d95 !important;}
.rider {animation:ride 9s ease-in-out infinite;}
@keyframes ride {0% {transform:translate(30px,125px);} 17% {transform:translate(30px,60px);}
  50% {transform:translate(150px,60px);} 58% {transform:translate(150px,30px);} 88%,100% {transform:translate(278px,30px);}}
.map .done {stroke-dasharray:400; stroke-dashoffset:400; animation:trail 9s ease-in-out infinite;}
@keyframes trail {0% {stroke-dashoffset:400;} 88%,100% {stroke-dashoffset:52;}}
.pulse {animation:pulse 1.6s ease-out infinite; transform-origin:300px 30px;}
@keyframes pulse {0% {transform:scale(.6); opacity:.35;} 100% {transform:scale(1.6); opacity:0;}}
.callbtn {width:40px; height:40px; border-radius:50%; background:#ede7fb; display:flex; align-items:center;
  justify-content:center; font-size:1.1rem; flex:none;}
.steps {display:flex; align-items:center; margin-top:.8rem;}
.steps .st {display:flex; flex-direction:column; align-items:center; width:58px; flex:none;}
.steps .st i {font-style:normal; width:26px; height:26px; border-radius:50%; background:#ececf0; display:flex;
  align-items:center; justify-content:center; font-size:.8rem; color:#8a8a8a !important;}
.steps .st span {font-size:.64rem; margin-top:.25rem; text-align:center; color:#8a8a8a !important; line-height:1.15;}
.steps .st.done i {background:#6d28d9; color:#fff !important; font-weight:800;}
.steps .st.done span, .steps .st.now span {color:#1b1b1f !important; font-weight:700;}
.steps .st.now i {background:#ede7fb; box-shadow:0 0 0 3px #c4b5fd;}
.steps .bar {flex:1; height:3px; background:#e4e4ea; margin-bottom:1.1rem;}
.steps .bar.done {background:#6d28d9;}
/* ---- simulated chat ---- */
.chat-h {font-weight:800; font-size:.98rem; margin:.4rem 0 .3rem;}
.chat {background:#f6f4fb; border-radius:16px; padding:.6rem; display:flex; flex-direction:column; gap:.35rem;
  max-height:230px; overflow-y:auto;}
.bub {max-width:78%; padding:.4rem .65rem; border-radius:14px; font-size:.84rem; line-height:1.3;}
.bub .tm {display:block; font-size:.6rem; opacity:.7; margin-top:.15rem; text-align:right;}
.bub.me {align-self:flex-end; background:#6d28d9; border-bottom-right-radius:4px;}
.bub.me, .bub.me * {color:#fff !important;}
.bub.pro {align-self:flex-start; background:#fff; border:1px solid #e6e1f5; border-bottom-left-radius:4px;}
[class*="st-key-chip_"] button {border-radius:999px !important; background:#fff !important; border:1.5px solid #d8ccf6 !important;
  min-height:0 !important; padding:.25rem .5rem !important;}
[class*="st-key-chip_"] button p {font-size:.78rem !important; color:#4c1d95 !important;}
.pro .callbtn + .callbtn {margin-left:.35rem;}
/* clean everyday header, like the current live homepage (no seasonal theme) */
.st-key-hhero {background:#fff !important; border-radius:0 !important; padding:1.3rem 1.05rem .4rem !important;
  border-bottom:1px solid #efeff2;}
.hh * {color:#0f0f0f !important;}
.ht {font-size:1.25rem !important; font-weight:800;}
.ht .chev {font-size:1rem; position:relative; top:-3px;}
.ha {color:#6b6b73 !important; font-size:.85rem !important; opacity:1 !important;}
.st-key-hhero [data-testid="stTextInput"] div[data-baseweb="input"] {background:#fff !important;
  border:1px solid #e1e1e6 !important; border-radius:10px !important;}
.spot {display:flex; justify-content:space-between; align-items:center; gap:.6rem; margin:.4rem 0 .5rem;
  background:linear-gradient(135deg,#1f1147,#3b1f8f 60%,#6e42e5); border-radius:16px; padding:1rem;}
.spot * {color:#fff !important;}
.spot .sk {font-size:.62rem; font-weight:800; letter-spacing:.12em; opacity:.85;}
.spot .stt {font-size:1.12rem; font-weight:800; line-height:1.25; margin:.3rem 0;}
.spot .ssub {font-size:.8rem; opacity:.85;}
.spot .sem {font-size:2.6rem;}
.st-key-hcta button {background:#6e42e5 !important; height:46px;}
.st-key-hcta button p {color:#fff !important;}
/* auto-rotating banner under the search box */
.hb {position:relative; border-radius:16px; overflow:hidden; margin:.15rem 0 .2rem;}
.hb-track {display:flex; width:300%; animation:hbslide 12s infinite;}
.hb-slide {width:33.3333%; display:flex; align-items:center; justify-content:space-between; padding:1rem 1rem 1.4rem; min-height:118px;}
.hb-k {font-size:.62rem; font-weight:800; letter-spacing:.12em;}
.hb-t {font-size:1.12rem; font-weight:800; line-height:1.2; margin:.25rem 0; color:#0f0f0f !important;}
.hb-s {font-size:.8rem; color:#4a4a52 !important;}
.hb-e {font-size:3rem; filter:drop-shadow(0 4px 8px rgba(0,0,0,.15));}
.hb-dots {position:absolute; bottom:.5rem; left:0; right:0; display:flex; justify-content:center; gap:.3rem;}
.hb-dots i {width:6px; height:6px; border-radius:3px; background:rgba(0,0,0,.2); animation:hbdot 12s infinite;}
.hb-dots i:nth-child(2) {animation-delay:-8s;} .hb-dots i:nth-child(3) {animation-delay:-4s;}
@keyframes hbslide {0%,28% {transform:translateX(0);} 33%,61% {transform:translateX(-33.3333%);}
  66%,94% {transform:translateX(-66.6667%);} 100% {transform:translateX(0);}}
@keyframes hbdot {0%,30% {width:16px; background:#0f0f0f;} 33%,100% {width:6px; background:rgba(0,0,0,.2);}}
</style>

""", unsafe_allow_html=True)

# ------------------------------------------------------------------ data (typical gaps are assumptions, not UC data)
SERVICES = {
    "Men's haircut": dict(icon="✂️", gap=28, pro="Vikram", day7=None,
                          nudge="Due for a trim? ✂️ {pro} has a slot this Saturday."),
    "Women's haircut & salon": dict(icon="💇‍♀️", gap=42, pro="Priya", day7=None,
                                    nudge="Time for your next salon visit? {pro} is free this Saturday."),
    "Spa & massage": dict(icon="💆", gap=30, pro="Meera", day7=None,
                          nudge="Been a month: time to unwind again? {pro} has a slot this weekend."),
    "Bathroom cleaning": dict(icon="🧽", gap=35, pro="Ramesh", day7=None,
                              nudge="Bathroom due for a clean? {pro} is free Saturday."),
    "Kitchen cleaning": dict(icon="🍳", gap=42, pro="Ramesh", day7=None,
                             nudge="Kitchen due for a shine? {pro} is free Saturday."),
    "AC service": dict(icon="❄️", gap=180, pro="Imran", day7="Is your AC still cooling well?",
                       nudge="Summer's coming: get your AC ready before the rush?"),
    "Full home cleaning": dict(icon="🏠", gap=90, pro="Ramesh", day7=None,
                               nudge="Guests coming? Time for a full home clean. {pro} is free Saturday."),
    "Electrician, plumber & carpenter": dict(icon="🔧", gap=365, pro="Suresh",
                                             day7="Is everything still working after the repair?",
                                             nudge="Anything else to fix at home? {pro} is free Saturday."),
}
# line icons for the home grid (Material Symbols, built into Streamlit) and a sample "next slot" tag
TILE = {"Men's haircut": ("content_cut", "40 mins"), "Women's haircut & salon": ("auto_awesome", ""),
        "Spa & massage": ("spa", "45 mins"), "Bathroom cleaning": ("shower", ""),
        "Kitchen cleaning": ("kitchen", "45 mins"), "AC service": ("ac_unit", "60 mins"),
        "Full home cleaning": ("cleaning_services", ""), "Electrician, plumber & carpenter": ("handyman", "30 mins")}
NEED_AGAIN = {"In about 3 weeks": 21, "In about a month": 30, "In about 6 weeks": 42, "In about 3 months": 90,
              "Once a year or less": 365, "Not sure": None}

HOME_ITEMS = {  # item: (typical gap in days, reminder text) — rough guides, labelled as such in the app
    "Air conditioner": (180, "AC service"),
    "Water purifier (RO)": (180, "Water purifier filter / service"),
    "Kitchen chimney": (90, "Chimney cleaning"),
    "Washing machine": (365, "Washing machine check-up"),
    "Sofa / carpets": (180, "Sofa / carpet cleaning"),
    "Pets at home": (60, "Pet-safe deep clean"),
    "Garden / balcony plants": (90, "Pest control check"),
}
LAST_DONE = {"Less than 3 months ago": 45, "3–6 months ago": 135, "6–12 months ago": 270,
             "Over a year ago / never / not sure": 400}

PROBLEMS = ["Stopped working", "Same problem came back", "Not cooling properly", "Leaking or dripping",
            "Strange noise or smell", "Something got damaged", "Still not clean", "Skin irritation or redness",
            "Not happy with the result", "Other"]
CHECKS = {  # simple, safe checks only: nothing that involves opening electrical parts or gas
    "Stopped working": ["Check the plug, switch and MCB/trip switch.", "Switch it off for 2 minutes, then on again."],
    "Same problem came back": ["Note when it started and what you see, so you can describe it exactly.",
                               "Take a photo or short video for yourself."],
    "Not cooling properly": ["Check the remote is on *Cool* mode at 24°C, not *Fan* or *Dry*.",
                             "Keep doors and windows closed for 15 minutes.", "Check the indoor filter isn't blocked."],
    "Leaking or dripping": ["Close the nearest valve or switch the appliance off.",
                            "Put a bucket or cloth under it and keep the area dry."],
    "Strange noise or smell": ["Switch it off. If it smells of gas or burning, leave it off and get help now."],
    "Something got damaged": ["Take clear photos of the damage for yourself before anything is moved."],
    "Still not clean": ["Note which areas were missed, with a photo for yourself."],
    "Skin irritation or redness": ["Rinse with cool water and avoid other products on that area.",
                                   "If it's painful, swelling or spreading, see a doctor."],
    "Not happy with the result": ["Note exactly what isn't as agreed, so the fix is clear."],
}
def checks_for(service, picked):
    out = [c for p in picked for c in CHECKS.get(p, [])]
    return list(dict.fromkeys(out))[:5] or ["Note when it started and take a photo for yourself."]

TODAY = dt.date.today()
MAX_AI_CALLS = 12

# ------------------------------------------------------------------ state
S = st.session_state
DEFAULTS = dict(step="choose", service=None, slot=None, backup=None, backup_kind=None, log=[], delay=0,
                outcome=None, happy=None, saved_pro=False, need_days=None, issue_open=False, ai_calls=0,
                plan=None, plan_note=None, triage=None, chat=[], ai_status=None)
for k, v in DEFAULTS.items():
    S.setdefault(k, v)


def go(step: str) -> None:
    S.step = step
    st.rerun()


def reset() -> None:
    for k, v in DEFAULTS.items():
        S[k] = [] if isinstance(v, list) else v
    st.rerun()


def fmt(t: dt.datetime) -> str:
    return t.strftime("%a %d %b, %-I:%M %p")


def card(html: str, cls: str = "") -> None:
    st.markdown(f"<div class='card {cls}'>{html}</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ optional AI (Groq, free tier)
def _secret(name: str) -> str | None:
    try:
        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:
        pass
    return os.environ.get(name)


# AI providers, tried in order: the first one with a key set is used. Keys live in Streamlit Secrets / env only.
PROVIDERS = [
    ("MISTRAL_API_KEY", "https://api.mistral.ai/v1/chat/completions", "mistral-small-latest"),
    ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions", "llama-3.3-70b-versatile"),
]


def ai_available() -> bool:
    return any(_secret(k) for k, _, _ in PROVIDERS)


def ai(system: str, user: str, max_tokens: int = 600) -> str | None:
    if S.ai_calls >= MAX_AI_CALLS:
        return None
    for key_name, url, model in PROVIDERS:
        key = _secret(key_name)
        if not key:
            continue
        try:
            r = requests.post(url, timeout=40, headers={"Authorization": f"Bearer {key}"},
                              json={"model": model, "temperature": 0.3, "max_tokens": max_tokens,
                                    "messages": [{"role": "system", "content": system},
                                                 {"role": "user", "content": user}]})
            if r.status_code != 200:
                S.ai_status = f"{key_name.split('_')[0].title()} returned error {r.status_code}" + (
                    " (the key looks wrong or inactive)" if r.status_code in (401, 403) else
                    " (rate limit, try again in a minute)" if r.status_code == 429 else "")
                continue
            S.ai_calls += 1
            S.ai_status = f"✨ Written by AI ({key_name.split('_')[0].title()})"
            return r.json()["choices"][0]["message"]["content"].strip()
        except Exception as e:
            S.ai_status = f"{key_name.split('_')[0].title()} couldn't be reached ({type(e).__name__})"
            continue  # try the next provider, then fall back to the standard text
    return None


# ------------------------------------------------------------------ calendar file (.ics) — saved by the user
def ics(events: list[tuple[dt.date, str, str]]) -> str:
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//YourBookingYourChoice//prototype//EN", "CALSCALE:GREGORIAN"]
    for day, title, desc in events:
        esc = lambda s: s.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")
        out += ["BEGIN:VEVENT", f"UID:{uuid.uuid4()}@ybyc", f"DTSTAMP:{stamp}",
                f"DTSTART;VALUE=DATE:{day:%Y%m%d}", f"DTEND;VALUE=DATE:{day + dt.timedelta(days=1):%Y%m%d}",
                f"SUMMARY:{esc(title)}", f"DESCRIPTION:{esc(desc)}",
                "BEGIN:VALARM", "TRIGGER:PT9H", "ACTION:DISPLAY", f"DESCRIPTION:{esc(title)}", "END:VALARM",
                "END:VEVENT"]
    out.append("END:VCALENDAR")
    return "\r\n".join(out) + "\r\n"



def live_eta_html(pro, eta, mins_away, delay=0):
    """The live-tracking card: status line, animated map, professional, step tracker. All simulated."""
    late = delay > 0
    colour = "#b45309" if late else "#0f7a4f"
    status = (f"Running {delay} min late · now arriving {eta.strftime('%-I:%M %p')}" if late
              else f"On time · arriving {eta.strftime('%-I:%M %p')}")
    streets = "".join(f"<line x1='0' y1='{y}' x2='340' y2='{y}' />" for y in (30, 60, 95, 125)) + \
              "".join(f"<line x1='{x}' y1='0' x2='{x}' y2='150' />" for x in (30, 90, 150, 220, 300))
    return f"""
<div class='eta-card'>
  <div class='eta-top'><div><div class='eta-min'>{mins_away} min</div><div class='eta-sub'>away · 2.4 km</div></div>
    <div class='eta-pill' style='background:{colour}'>{status}</div></div>
  <div class='map'>
    <svg viewBox='0 0 340 150' preserveAspectRatio='xMidYMid slice'>
      <rect width='340' height='150' fill='#eef0ea'/>
      <rect x='160' y='70' width='50' height='45' rx='6' fill='#d9ecd2'/><rect x='40' y='5' width='40' height='45' rx='6' fill='#d9ecd2'/>
      <g stroke='#ffffff' stroke-width='9' stroke-linecap='round'>{streets}</g>
      <path d='M30 125 V60 H150 V30 H300' fill='none' stroke='#c4b5fd' stroke-width='5' stroke-dasharray='2 8' stroke-linecap='round'/>
      <path class='done' d='M30 125 V60 H150 V30 H300' fill='none' stroke='#6d28d9' stroke-width='5' stroke-linecap='round'/>
      <circle cx='300' cy='30' r='16' fill='#6d28d9' opacity='.18' class='pulse'/>
      <text x='300' y='37' font-size='20' text-anchor='middle'>🏠</text>
      <g class='rider'><circle r='13' fill='#fff' stroke='#6d28d9' stroke-width='2'/>
        <text y='6' font-size='15' text-anchor='middle'>🛵</text></g>
    </svg>
    <div class='map-tag'>📍 Live location (simulated)</div>
  </div>
  <div class='pro' style='margin-top:.7rem'><div class='avatar'>🧑‍🔧</div>
    <div style='flex:1;min-width:0'><b>{pro}</b> · ★ 4.8
      <div class='muted'>Verified · 5 yrs exp · simulated</div></div>
    <div class='callbtn'>💬</div><div class='callbtn'>📞</div></div>
  <div class='steps'>
    <div class='st done'><i>✓</i><span>Assigned</span></div><div class='bar done'></div>
    <div class='st done'><i>✓</i><span>Left last job</span></div><div class='bar done'></div>
    <div class='st now'><i>🛵</i><span>On the way</span></div><div class='bar'></div>
    <div class='st'><i>🏠</i><span>Arrived</span></div>
  </div>
</div>"""


CHAT_CHIPS = [  # (customer's tap, simulated reply); {m} = minutes away
    ("⏰ How far are you?", "About {m} min away. Coming soon! 🛵"),
    ("📍 Gate 2, 3rd floor", "Okay, noted 👍 I'll come to Gate 2."),
    ("🅿️ Park in the basement", "Sure, thanks for telling me."),
    ("🐕 Pet at home", "No problem, thanks for letting me know 🙂"),
    ("🔔 Call me at the gate", "Sure, I'll call when I reach the gate."),
    ("🧴 Bring all supplies?", "Yes, I'm bringing everything needed."),
]


def chat_with_pro(pro, mins_away):
    """Simulated chat: one-tap messages and automatic replies. Nothing is sent to anyone."""
    st.markdown(f"<div class='chat-h'>💬 Chat with {pro} <span class='muted'>(simulated)</span></div>",
                unsafe_allow_html=True)
    now = dt.datetime.now()
    bubbles = "".join(
        f"<div class='bub {who}'>{txt}<span class='tm'>{tm}</span></div>" for who, txt, tm in S.chat
    ) or f"<div class='muted' style='text-align:center'>Tap a message below. {pro} usually replies in a minute.</div>"
    st.markdown(f"<div class='chat'>{bubbles}</div>", unsafe_allow_html=True)
    cols = st.columns(2)
    for i, (msg, reply) in enumerate(CHAT_CHIPS):
        if cols[i % 2].button(msg, key=f"chip_{i}"):
            tm = now.strftime("%-I:%M %p")
            S.chat = S.chat + [("me", msg, tm), ("pro", f"{reply.format(m=mins_away)}", tm)]
            st.rerun()


PERSONAL_CARE = ("haircut", "salon", "spa")   # services on a person, not on a home or appliance


def standard_help(what, days_ago, picked, problem):
    """Rule-based answer used when AI is off or unavailable."""
    personal = any(w in what.lower() for w in PERSONAL_CARE)
    checks = "\n".join(f"- {c}" for c in checks_for(what, picked))
    if personal:
        cover = ("Many salons and providers offer a free touch-up or fix if you report it within a few days. "
                 f"At {days_ago} days, it's worth asking.")
        ask = "Could you please arrange a touch-up or fix?"
        danger = "⚠️ If there's pain, swelling or a spreading rash, see a doctor."
    else:
        cover = (f"Many providers offer a service warranty for a few weeks after the job. At {days_ago} days, "
                 "it's worth asking the provider.")
        ask = "Could you please arrange a check under the service warranty?"
        danger = "⚠️ If you smell gas or burning, or see sparks, switch off and get help immediately."
    return (f"**Quick safe checks**\n{checks}\n\n**Is it likely covered?** {cover}\n\n**Message you can send**\n"
            f"> Hi, my {what} booking was {days_ago} days ago. Since then: {problem.lower()}. {ask} Thanks.\n\n"
            f"{danger}")

# ------------------------------------------------------------------ header
TITLES = {"choose": ("Your booking, your choice", "Home services that ask you first"),
          "slot": ("Pick a time", "Step 1 of 5 · Book"), "backup": ("Backup slot", "Step 2 of 5 · Just in case"),
          "day": ("Booking day", "Step 3 of 5 · Live ETA"), "decision": ("What would you like?", "Step 3 of 5 · You decide"),
          "cancelled": ("Cancelled", "Full refund · no fee"), "happy": ("Happy Check", "Step 4 of 5 · After the job"),
          "plan": ("My Home", "Step 5 of 5 · Your care plan"), "help": ("Something not right?", "Help after a service")}
if S.step != "choose":
    t, s = TITLES.get(S.step, TITLES["choose"])
    st.markdown(f"<div class='hero'><div class='t'>{t}</div>"
                f"<div class='s'>{s}</div></div>", unsafe_allow_html=True)
    STEPS = ["slot", "backup", "day", "decision", "happy", "plan"]
    pos = STEPS.index(S.step) if S.step in STEPS else len(STEPS) - 1
    st.progress((pos + 1) / len(STEPS))
    if st.button("← Home", key="home_btn"):
        reset()

# ================================================================== 0. home screen
if S.step == "choose":
    with st.container(key="hhero"):
        st.markdown("<div class='hh'><div class='ht'>Home <span class='chev'>⌄</span></div>"
                    "<div class='ha'>Set your location</div></div>", unsafe_allow_html=True)
        q = st.text_input("Search", placeholder="🔍  Search for ‘Facial’",
                          label_visibility="collapsed").strip().lower()
        st.markdown("<div class='hb'><div class='hb-track'><div class='hb-slide' style='background:linear-gradient(120deg,#ede7fe,#d9ccfb)'><div class='hb-txt'><div class='hb-k' style='color:#4c1d95 !important'>NEW · BACKUP SLOT</div><div class='hb-t'>Never lose your Saturday</div><div class='hb-s'>If plans change, we ask you first</div></div><div class='hb-e'>🗓️</div></div><div class='hb-slide' style='background:linear-gradient(120deg,#fff1e0,#ffd9b0)'><div class='hb-txt'><div class='hb-k' style='color:#9a3412 !important'>NEW · LIVE ETA</div><div class='hb-t'>Know exactly when they'll arrive</div><div class='hb-s'>Live map, chat and updates</div></div><div class='hb-e'>🛵</div></div><div class='hb-slide' style='background:linear-gradient(120deg,#e2f6ec,#bfead3)'><div class='hb-txt'><div class='hb-k' style='color:#065f46 !important'>NEW · HAPPY CHECK</div><div class='hb-t'>Not happy? We fix it first</div><div class='hb-s'>A quick check after every job</div></div><div class='hb-e'>😊</div></div></div><div class='hb-dots'><i></i><i></i><i></i></div></div>", unsafe_allow_html=True)

    st.markdown("<div class='promos'>"
                "<div class='promo' style='background:linear-gradient(135deg,#4c1d95,#7c3aed)'><div class='top'><span class='b'>New</span><span class='e'>🔁</span></div>"
                "<span class='n'>Backup slot</span></div>"
                "<div class='promo' style='background:linear-gradient(135deg,#b45309,#e08a2c)'><div class='top'><span class='b'>New</span><span class='e'>🛵</span></div>"
                "<span class='n'>Live ETA</span></div>"
                "<div class='promo' style='background:linear-gradient(135deg,#0f6b4f,#1f9d6e)'><div class='top'><span class='b'>New</span><span class='e'>😊</span></div>"
                "<span class='n'>Happy Check</span></div>"
                "<div class='promo' style='background:linear-gradient(135deg,#9d174d,#db2777)'><div class='top'><span class='b'>New</span><span class='e'>🏡</span></div>"
                "<span class='n'>My Home</span></div>"
                "</div>", unsafe_allow_html=True)

    shown = [n for n in SERVICES if q in n.lower()] or list(SERVICES)
    for r in range(0, len(shown), 4):
        cols = st.columns(4)
        for j, name in enumerate(shown[r:r + 4]):
            icon, tag = TILE.get(name, ("home_repair_service", ""))
            with cols[j]:
                st.markdown(f"<div class='eta'>{tag or '&nbsp;'}</div>", unsafe_allow_html=True)
                if st.button(f":material/{icon}:", key=f"tile_{r + j}", help=name):
                    S.service = name
                    go("slot")
                st.markdown(f"<div class='cap'>{name}</div>", unsafe_allow_html=True)

    st.markdown("<div class='sec2'>In the spotlight</div>"
                "<div class='spot'><div><div class='sk'>NEW · YOUR BOOKING, YOUR CHOICE</div>"
                "<div class='stt'>Plans change.<br>You decide what happens.</div>"
                "<div class='ssub'>Pick a backup slot while booking</div></div><div class='sem'>🗓️</div></div>",
                unsafe_allow_html=True)
    if st.button("Try it: book with a backup slot", key="hcta", type="primary"):
        S.service = "Women's haircut & salon"
        go("slot")

    h1, h2 = st.columns([3, 1])
    h1.markdown("<div class='sec2'>Smart tools</div>", unsafe_allow_html=True)
    with h2:
        if st.button(":material/auto_awesome:", key="fab", help="Something not right after a service?"):
            go("help")
    cols = st.columns(4)
    for j, (icon, name, step) in enumerate([("home", "My Home care plan", "plan"),
                                            ("build", "Something not right?", "help")]):
        with cols[j]:
            if st.button(f":material/{icon}:", key=f"smart_{j}", help=name):
                go(step)
            st.markdown(f"<div class='cap'>{name}</div>", unsafe_allow_html=True)

# ================================================================== 1. pick a slot
elif S.step == "slot":
    sv = SERVICES[S.service]
    card(f"<div class='pro'><div class='avatar'>{sv['icon']}</div><div><div class='big'>{S.service}</div>"
         f"<div class='muted'>Choose a day and time</div></div></div>", "soft")
    days = [TODAY + dt.timedelta(days=i) for i in range(1, 6)]
    day = st.radio("Day", days, format_func=lambda d: d.strftime("%a %d"), horizontal=True)
    time = st.radio("Time", ["9:00 AM", "11:00 AM", "2:00 PM", "4:00 PM", "6:00 PM"], horizontal=True, index=1)
    if st.button("Continue", type="primary"):
        S.slot = dt.datetime.combine(day, dt.datetime.strptime(time, "%I:%M %p").time())
        go("backup")

# ================================================================== 2. backup slot pop-up
elif S.step == "backup":
    card(f"<div class='muted'>Your slot</div><div class='big'>{SERVICES[S.service]['icon']} {S.service}<br>"
         f"{fmt(S.slot)}</div>", "soft")
    st.markdown("<div class='muted'>If anything changes on the day, we'll <b>ask you first</b> and suggest this "
                "slot. It's a preference, not a second booking.</div>", unsafe_allow_html=True)
    later = S.slot + dt.timedelta(hours=5) if S.slot.hour <= 13 else S.slot + dt.timedelta(days=1)
    nextday = S.slot + dt.timedelta(days=1)
    options = {f"🔁 {fmt(later)}": ("slot", later), f"🔁 {fmt(nextday)}": ("slot", nextday),
               "❌ Just cancel & give me a full refund": ("cancel", None), "Skip": ("skip", None)}
    pick = st.radio("Backup plan", list(options), index=0, label_visibility="collapsed")
    if st.button("Confirm booking (simulated)", type="primary"):
        S.backup_kind, S.backup = options[pick]
        S.log = [f"Booked {S.service} for {fmt(S.slot)}"]
        go("day")

# ================================================================== 3. booking day: live ETA + simulate events
elif S.step == "day":
    sv = SERVICES[S.service]
    backup_txt = (fmt(S.backup) if S.backup_kind == "slot" else "Cancel & full refund" if S.backup_kind == "cancel"
                  else "None chosen")
    card(f"<div class='big'>{sv['icon']} {S.service} · {fmt(S.slot)}</div>"
         f"<div class='muted'>Backup plan: {backup_txt}</div>")
    eta = S.slot + dt.timedelta(minutes=S.delay)
    st.markdown(live_eta_html(sv["pro"], eta, 25, S.delay), unsafe_allow_html=True)
    chat_with_pro(sv["pro"], 25)
    st.markdown("<div class='muted'>Simulate what happens on the day:</div>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    if c1.button("✅ On time"):
        S.outcome = "done"
        S.log.append(f"{sv['pro']} arrived on time; job done")
        go("happy")
    if c2.button("⏰ 30 min late"):
        S.delay, S.outcome = 30, "late"
        go("decision")
    if c3.button("❌ Can't make it"):
        S.outcome = "cant"
        go("decision")

# ================================================================== 4. "What would you like?"
elif S.step == "decision":
    sv = SERVICES[S.service]
    if S.outcome == "late":
        new = S.slot + dt.timedelta(minutes=S.delay)
        card(f"<div class='big'>⏰ {sv['pro']} is now arriving at {new.strftime('%-I:%M %p')}, {S.delay} min late."
             "</div><div class='muted'>You're being asked as soon as we know, not at the last minute.</div>", "warn")
        st.markdown(live_eta_html(sv["pro"], new, 25 + S.delay, S.delay), unsafe_allow_html=True)
        chat_with_pro(sv["pro"], 25 + S.delay)
    else:
        card(f"<div class='big'>Your {S.slot.strftime('%-I:%M %p')} slot isn't possible today.</div>"
             "<div class='muted'>Sorry about this. You choose what happens next.</div>", "warn")

    choices = []
    if S.outcome == "late":
        choices.append("⏳ I'll wait")
    if S.backup_kind == "slot":
        choices.append(f"🔁 Move to my backup ({fmt(S.backup)})")
    choices += ["🕐 Pick another slot", "❌ Cancel & full refund (no fee)", "📞 Talk to a person"]
    pick = st.radio("Your choice", choices, label_visibility="collapsed")
    c1, c2 = st.columns(2)
    if c1.button("Confirm", type="primary"):
        if pick.startswith("⏳"):
            S.log.append(f"Chose to wait; {sv['pro']} arrived {S.delay} min late; job done")
            S.outcome = "done"
            go("happy")
        elif pick.startswith("🔁"):
            S.log.append(f"Moved to backup {fmt(S.backup)}, as you chose; job done")
            S.slot, S.outcome = S.backup, "done"
            go("happy")
        elif pick.startswith("🕐"):
            S.slot, S.outcome = S.slot + dt.timedelta(days=1), "done"
            S.log.append(f"Picked a new slot: {fmt(S.slot)}; job done")
            go("happy")
        elif pick.startswith("❌"):
            S.log.append("Cancelled with a full refund, no cancellation fee (UC caused the change)")
            S.outcome = "cancelled"
            go("cancelled")
        else:
            st.info("📞 In the real feature, a person would call you within minutes. "
                    "This prototype doesn't contact anyone.")
    if c2.button("😴 Simulate: no reply for 1 hour"):
        if S.backup_kind == "slot":
            S.log.append(f"No reply in 1 hour → moved to your backup {fmt(S.backup)}, as you chose; job done")
            S.slot, S.outcome = S.backup, "done"
            go("happy")
        elif S.backup_kind == "cancel":
            S.log.append("No reply in 1 hour → cancelled with a full refund, as you chose")
            S.outcome = "cancelled"
            go("cancelled")
        else:
            st.info("No backup was chosen, so the booking is kept and a person calls you (simulated).")

# ================================================================== cancelled
elif S.step == "cancelled":
    card("<div class='big'>Booking cancelled · full refund · no fee</div>"
         "<div class='muted'>Because the change came from the company, cancelling costs you nothing.</div>", "ok")
    for line in S.log:
        st.markdown(f"<div class='tl'>{line}</div>", unsafe_allow_html=True)
    st.markdown("You can still build your **My Home** care plan.")
    if st.button("Continue to My Home plan", type="primary"):
        go("plan")
    if st.button("Start over"):
        reset()

# ================================================================== 5. Happy Check
elif S.step == "happy":
    sv = SERVICES[S.service]
    for line in S.log:
        st.markdown(f"<div class='tl'>{line}</div>", unsafe_allow_html=True)
    mood = st.radio("How happy are you with today's service?", ["😞", "😐", "😊", "🤩"], horizontal=True, index=None)
    if mood in ("😊", "🤩"):
        S.happy = True
        S.saved_pro = st.checkbox(f"⭐ Save {sv['pro']} as my professional (booked if available)", value=True)
        need = st.radio("When do you usually need this again?", list(NEED_AGAIN), horizontal=False)
        S.need_days = NEED_AGAIN[need] or sv["gap"]
        if NEED_AGAIN[need] == 365:
            st.markdown("<div class='muted'>Got it: no reminder for this one soon. Your My Home plan can cover "
                        "other things your home needs.</div>", unsafe_allow_html=True)
    elif mood in ("😞", "😐"):
        S.happy = False
        reason = st.radio("Sorry! What went wrong?", ["Professional was late", "Booking was changed",
                                                      "Work quality", "Bill was higher than expected", "Something else"])
        S.issue_open = not st.checkbox("Mark as resolved (after the callback)")
        card("📞 A person will call you back today <i>(simulated)</i>. <b>No reminders or offers</b> until "
             "this is sorted.", "warn" if S.issue_open else "ok")
    if sv["day7"]:
        st.markdown("**Day 7 check**")
        ok = st.radio(sv["day7"], ["👍 Yes", "👎 No"], horizontal=True, index=None)
        if ok == "👎 No":
            card("🛠️ A free warranty visit would be booked in one tap, with no support queue <i>(simulated)</i>. "
                 "Use <b>Something not right?</b> below for help right now.", "warn")
    if mood and st.button("Next: my reminders & My Home plan", type="primary"):
        go("plan")

# ================================================================== 6. My Home plan (the real task)
elif S.step == "plan":
    sv = SERVICES.get(S.service or "", None)
    st.markdown("<div class='muted'>This part is real: tell it about <b>your</b> home and get reminders you can "
                "save to your own calendar. Nothing is sent anywhere.</div>", unsafe_allow_html=True)
    items = st.multiselect("What do you have at home?", list(HOME_ITEMS),
                           placeholder="Tap everything that applies")
    last = {i: st.selectbox(f"{i}: last serviced or cleaned", list(LAST_DONE), key=f"last_{i}") for i in items}
    household = st.radio("Who lives with you?", ["Alone", "Partner / spouse", "Family with kids",
                                                 "Parents / elderly", "Flatmates"], horizontal=True, index=None)

    if st.button("Make my plan", type="primary"):
        plan = []
        if sv and S.happy and S.need_days and S.need_days < 365 and not S.issue_open:
            who = sv["pro"] if S.saved_pro else "a professional"
            plan.append(dict(date=TODAY + dt.timedelta(days=S.need_days), what=S.service,
                             why="based on what you told us in the Happy Check",
                             msg=sv["nudge"].format(pro=who)))
        for i in items:
            gap, what = HOME_ITEMS[i]
            due = TODAY + dt.timedelta(days=max(7, gap - LAST_DONE[last[i]]))
            if i == "Air conditioner" and TODAY.month in (10, 11, 12, 1, 2):
                due = min(due, dt.date(TODAY.year + (TODAY.month >= 10), 3, 15))  # before summer
            plan.append(dict(date=due, what=what, why=f"{i}: typical every ~{gap // 30} months",
                             msg=f"{what} is probably due. Book it when it suits you."))
        plan.sort(key=lambda p: p["date"])
        note = None
        if plan:
            draft = ai("You write short, warm reminder messages for a home-services app in India. Return ONLY JSON: "
                       '{"intro": "<one sentence>", "messages": ["<one line per item, same order>"]}. '
                       "No prices, no discounts, no promises of availability. Max 14 words per message.",
                       json.dumps({"household": household, "items": [{"what": p["what"], "when": str(p["date"])}
                                                                     for p in plan]}))
            try:
                d = json.loads(draft[draft.index("{"): draft.rindex("}") + 1]) if draft else None
                if d and len(d.get("messages", [])) == len(plan):
                    for p, m in zip(plan, d["messages"]):
                        p["msg"] = m
                    note = d.get("intro")
            except Exception:
                pass
        S.plan, S.plan_note = plan, note

    if S.plan is not None:
        if not S.plan:
            st.info("Nothing to plan yet: tick something you have at home above.")
        else:
            if S.plan_note:
                st.markdown(f"✨ {S.plan_note}")
            in90 = [p for p in S.plan if (p["date"] - TODAY).days <= 90]
            st.markdown(f"**{len(in90)} reminder{'s' if len(in90) != 1 else ''} in the next 90 days**, "
                        f"{len(S.plan) - len(in90)} later")
            for p in S.plan:
                soon = (p["date"] - TODAY).days <= 90
                card(f"<div class='muted'>{p['date']:%a %d %b %Y}{' · next 90 days' if soon else ''}</div>"
                     f"<b>{p['what']}</b><br>{p['msg']}<div class='muted'>{p['why']}</div>",
                     "soft" if soon else "")
            st.download_button("📅 Save reminders to my calendar (.ics)", type="primary",
                               data=ics([(p["date"], f"Reminder: {p['what']}", p["msg"]) for p in S.plan]),
                               file_name="my_home_reminders.ics", mime="text/calendar")
            st.markdown("<div class='muted'>Timings are rough guides, not expert advice. Open the file on your phone "
                        "to add the reminders to your calendar.</div>", unsafe_allow_html=True)

    if st.button("Start over"):
        reset()

# ================================================================== always available: post-service helper
if S.step in ("happy", "plan", "cancelled", "help"):
    st.divider()
    with st.expander("🛠️ Something not right after a service?", expanded=S.step == "help"):
        st.markdown("<div class='muted'>Describe the problem. You'll get simple safe checks and a message you can "
                    "send yourself. Nothing is sent for you.</div>", unsafe_allow_html=True)
        what = st.selectbox("Service", list(SERVICES) + ["Plumbing", "Appliance repair", "Other"])
        days_ago = st.slider("Days since the service", 0, 30, 5)
        picked = st.pills("What's wrong? (tap all that apply)", PROBLEMS, selection_mode="multi", key="prob_pick")
        extra = st.text_input("Anything else? (optional)", placeholder="e.g. started yesterday evening")
        problem = "; ".join(picked or []) + (f". {extra.strip()}" if extra.strip() else "")
        clicked = st.button("Help me", type="primary")
        if clicked and not problem.strip():
            st.warning("Tap at least one problem above first.")
        if clicked and problem.strip():
            out = ai("You help a customer in India whose home service has a problem afterwards. Reply in short "
                     "markdown with three parts: **Quick safe checks** (max 4 bullets, nothing that involves opening "
                     "electrical parts or gas), **Is it likely covered?** (one or two sentences: many providers offer a "
                     "service warranty, so ask the provider; don't state specific policies), and **Message you can "
                     "send** (a polite 3-4 line message the customer can copy and send themselves). Never claim to "
                     "contact anyone. If anything sounds dangerous (gas smell, sparks, burning), say to switch off and "
                     "get help immediately.",
                     f"Service: {what}. Days since service: {days_ago}. Problem: {problem.strip()}")
            S.ai_status = None if out is None and not ai_available() else S.ai_status
            S.triage = out or standard_help(what, days_ago, picked or [], problem.strip())
            S.triage_ai = out is not None
        if S.triage:
            st.markdown(S.triage)
            if S.get("triage_ai"):
                st.caption(S.ai_status or "✨ Written by AI")
            elif not ai_available():
                st.caption("AI is off (no key set in Secrets), so this is the standard checklist.")
            else:
                st.caption(f"{S.ai_status or 'AI unavailable'}, so this is the standard checklist.")

st.markdown("<div class='muted' style='margin-top:1.5rem'>Prototype for a discovery project on first-time customers "
            "rebooking within 90 days. No data is stored.</div>", unsafe_allow_html=True)
