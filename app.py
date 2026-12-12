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

AI: optional. Put a free GROQ_API_KEY in Streamlit Secrets / environment. Without it, rule-based text is used.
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
[class*="st-key-tile_"] button p {font-size:.8rem !important;}
[class*="st-key-tile_"] button:hover {background:#ece6fb !important;}
[data-testid="stHorizontalBlock"] {flex-wrap:nowrap !important; gap:.5rem !important;}
[data-testid="stColumn"] {min-width:0 !important; flex:1 1 0 !important; width:auto !important;}
[class*="st-key-tile_"], [class*="st-key-tile_"] > div, [class*="st-key-tile_"] .stButton, [class*="st-key-tile_"] button {width:100% !important; max-width:100% !important;}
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
}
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

TODAY = dt.date.today()
MAX_AI_CALLS = 12

# ------------------------------------------------------------------ state
S = st.session_state
DEFAULTS = dict(step="choose", service=None, slot=None, backup=None, backup_kind=None, log=[], delay=0,
                outcome=None, happy=None, saved_pro=False, need_days=None, issue_open=False, ai_calls=0,
                plan=None, plan_note=None, triage=None)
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


def ai(system: str, user: str, max_tokens: int = 600) -> str | None:
    key = _secret("GROQ_API_KEY")
    if not key or S.ai_calls >= MAX_AI_CALLS:
        return None
    try:
        r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=40,
                          headers={"Authorization": f"Bearer {key}"},
                          json={"model": "llama-3.3-70b-versatile", "temperature": 0.3, "max_tokens": max_tokens,
                                "messages": [{"role": "system", "content": system},
                                             {"role": "user", "content": user}]})
        r.raise_for_status()
        S.ai_calls += 1
        return r.json()["choices"][0]["message"]["content"].strip()
    except Exception:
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


# ------------------------------------------------------------------ header
TITLES = {"choose": ("Your booking, your choice", "Home services that ask you first"),
          "slot": ("Pick a time", "Step 1 of 5 · Book"), "backup": ("Backup slot", "Step 2 of 5 · Just in case"),
          "day": ("Booking day", "Step 3 of 5 · Live ETA"), "decision": ("What would you like?", "Step 3 of 5 · You decide"),
          "cancelled": ("Cancelled", "Full refund · no fee"), "happy": ("Happy Check", "Step 4 of 5 · After the job"),
          "plan": ("My Home", "Step 5 of 5 · Your care plan"), "help": ("Something not right?", "Help after a service")}
t, s = TITLES.get(S.step, TITLES["choose"])
st.markdown(f"<div class='hero'><div class='tag'>CONCEPT PROTOTYPE</div><div class='t'>{t}</div>"
            f"<div class='s'>{s}</div></div>", unsafe_allow_html=True)
if S.step == "choose":
    st.markdown("<div class='muted'>A prototype of a feature for a home-services app such as Urban Company. "
                "Not affiliated with Urban Company. <b>Nothing is really booked or sent</b>: bookings, professionals "
                "and delays are simulated. My Home uses only what you type.</div>", unsafe_allow_html=True)
else:
    STEPS = ["slot", "backup", "day", "decision", "happy", "plan"]
    pos = STEPS.index(S.step) if S.step in STEPS else len(STEPS) - 1
    st.progress((pos + 1) / len(STEPS))
    if st.button("← Home", key="home_btn"):
        reset()

# ================================================================== 0. home screen
if S.step == "choose":
    st.markdown("<div class='promos'>"
                "<div class='promo' style='background:linear-gradient(135deg,#5b21b6,#7c3aed)'><span class='b'>New</span>"
                "<span class='n'>Backup slot: you choose if plans change</span></div>"
                "<div class='promo' style='background:linear-gradient(135deg,#b45309,#e08a2c)'><span class='b'>New</span>"
                "<span class='n'>Live ETA + “What would you like?”</span></div>"
                "<div class='promo' style='background:linear-gradient(135deg,#0f766e,#14a37f)'><span class='b'>New</span>"
                "<span class='n'>Happy Check after every job</span></div>"
                "</div>", unsafe_allow_html=True)
    q = st.text_input("Search", placeholder="🔍  Search for ‘haircut’", label_visibility="collapsed").strip().lower()
    shown = [n for n in SERVICES if q in n.lower()] or list(SERVICES)
    st.markdown("<div class='sec'>Book a service</div>", unsafe_allow_html=True)
    cols = st.columns(3)
    for i, name in enumerate(shown):
        if cols[i % 3].button(f"{SERVICES[name]['icon']}\n\n{name}", key=f"tile_{i}"):
            S.service = name
            go("slot")
    st.markdown("<div class='sec'>✨ Smart tools</div>", unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    if c1.button("🏡\n\nMy Home care plan", key="tile_plan"):
        go("plan")
    if c2.button("🛠️\n\nSomething not right?", key="tile_help"):
        go("help")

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
    card(f"<div class='pro'><div class='avatar'>🧑‍🔧</div><div><b>{sv['pro']}</b> · ★ 4.8 <span class='muted'>"
         f"(simulated)</span><div class='muted'>Verified professional · 5 yrs experience</div></div></div>"
         f"<div style='margin-top:.5rem'><b>On the way</b>, arriving ~{eta.strftime('%-I:%M %p')}"
         + (f" <b>({S.delay} min late)</b>" if S.delay else "") + "</div>"
         "<div style='height:110px;border-radius:12px;margin:.5rem 0;background:repeating-linear-gradient(45deg,#ece6fb,"
         "#ece6fb 10px,#f5f1fd 10px,#f5f1fd 20px);display:flex;align-items:center;justify-content:center;"
         "font-size:.8rem;color:#6d28d9'>📍 Live map (simulated)</div>"
         "<div class='tl'>Assigned</div><div class='tl'>Finishing previous job</div>"
         f"<div class='tl'>On the way</div><div class='tl dim'>Arrived</div>", "soft")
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
        problem = st.text_area("What's wrong?", placeholder="e.g. AC not cooling properly since yesterday")
        if st.button("Help me") and problem.strip():
            out = ai("You help a customer in India whose home service has a problem afterwards. Reply in short "
                     "markdown with three parts: **Quick safe checks** (max 4 bullets, nothing that involves opening "
                     "electrical parts or gas), **Is it likely covered?** (one or two sentences: many providers offer a "
                     "service warranty, so ask the provider; don't state specific policies), and **Message you can "
                     "send** (a polite 3-4 line message the customer can copy and send themselves). Never claim to "
                     "contact anyone. If anything sounds dangerous (gas smell, sparks, burning), say to switch off and "
                     "get help immediately.",
                     f"Service: {what}. Days since service: {days_ago}. Problem: {problem.strip()}")
            S.triage = out or (
                "**Quick safe checks**\n- Switch it off and on again, and check the plug and switch.\n"
                "- For an AC: check the remote mode is *Cool* and the filter isn't blocked.\n"
                "- For water problems: check the tap/valve that was worked on.\n- Note when it started and take a photo "
                "for yourself.\n\n**Is it likely covered?** Many providers offer a service warranty for a few weeks "
                f"after the job. At {days_ago} days, it's worth asking the provider.\n\n**Message you can send**\n"
                f"> Hi, I had a {what.lower()} service {days_ago} days ago. Since then: {problem.strip()} "
                "Could you please arrange a check under the service warranty? Thanks.\n\n"
                "⚠️ If you smell gas or burning, or see sparks, switch off and get help immediately.")
        if S.triage:
            st.markdown(S.triage)
            if not _secret("GROQ_API_KEY"):
                st.caption("AI is off (no key set), so this is the standard checklist.")

st.markdown("<div class='muted' style='margin-top:1.5rem'>Prototype for a discovery project on first-time customers "
            "rebooking within 90 days. No data is stored.</div>", unsafe_allow_html=True)
