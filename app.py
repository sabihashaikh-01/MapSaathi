"""MapSaathi: AI-assisted map data quality review for Hyderabad."""
import json

import pandas as pd
import requests
import streamlit as st


AREAS = {  # south, west, north, east
    "Madhapur": "17.435,78.375,17.460,78.400",
    "Gachibowli": "17.430,78.335,17.455,78.365",
    "Ameerpet": "17.428,78.438,17.448,78.458",
}
SERVERS = ["https://overpass-api.de/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]


def fetch_elements(area):
    box = AREAS[area]
    query = f"""[out:json][timeout:50];(
      way["highway"~"^(primary|secondary|tertiary|residential)$"]({box});
      nwr["amenity"~"^(hospital|pharmacy|restaurant|bank)$"]({box});
    );out center tags;"""
    for server in SERVERS:
        try:
            r = requests.post(server, data={"data": query}, timeout=60,
                              headers={"User-Agent": "MapSaathi portfolio project"})
            r.raise_for_status()
            return r.json()["elements"]
        except (requests.RequestException, ValueError):
            if server == SERVERS[-1]:
                raise


def find_issues(elements):
    issues, seen = [], {}
    for item in elements:
        tags, point = item.get("tags", {}), item.get("center", item)
        name, kind = tags.get("name", ""), tags.get("amenity") or tags.get("highway")
        found = []
        if not name:
            found.append(("Missing name", "High" if kind == "hospital" else "Medium"))
        if "amenity" in tags:
            if "opening_hours" not in tags:
                found.append(("Missing opening hours", "Low"))
            if name:
                places = seen.setdefault((name.lower().strip(), kind), [])
                if any(abs(a - point["lat"]) < 0.001 and abs(o - point["lon"]) < 0.001 for a, o in places):
                    found.append(("Possible duplicate", "High"))
                places.append((point["lat"], point["lon"]))
        elif "maxspeed" not in tags:
            found.append(("Missing speed limit", "Low"))
        for issue, severity in found:
            issues.append({"id": f"{item['type']}/{item['id']}", "name": name or "unnamed " + kind,
                           "issue": issue, "severity": severity, "lat": point["lat"],
                           "lon": point["lon"], "tags": json.dumps(tags)})
    return pd.DataFrame(issues, columns=["id", "name", "issue", "severity", "lat", "lon", "tags"])


CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600&family=Shantell+Sans:wght@500;600&display=swap');
.stApp {background:#FAFBF8; color:#2F3E46;}
.stApp p, .stApp label, .stApp li, .stApp button, .stApp input {font-family:'Figtree',sans-serif;}
.stApp h1, .stApp h3, [data-testid="stMetricValue"] {font-family:'Shantell Sans',cursive !important; color:#2F3E46;}
.block-container {max-width:1080px; padding-top:3.5rem;}
[data-testid="stSidebar"] {background:#F0F4EF; border-right:1px solid #DDE5DC;}
.hero {background:#E8F0EA; border:1px solid #D5E2D8; border-radius:20px; padding:28px 34px 8px;
  margin-bottom:20px; animation:rise .6s ease-out;}
.hero h1 {font-size:2.7rem; margin:0; padding:0;}
.hero p {margin:4px 0 0; font-size:1.05rem; color:#52666B;}
.route {width:100%; height:48px;}
.route path {fill:none; stroke:#5F8575; stroke-width:2.5; stroke-linecap:round;
  stroke-dasharray:700; animation:draw 2s ease-out;}
[data-testid="stMetric"] {background:#fff; border:1px solid #E1E7E0; border-radius:14px; padding:16px 20px;
  transition:transform .2s, border-color .2s;}
[data-testid="stMetric"]:hover {transform:translateY(-2px); border-color:#5F8575;}
.stButton button, .stDownloadButton button, .stFormSubmitButton button {border-radius:10px;}
@keyframes rise {from {opacity:0; transform:translateY(10px);}}
@keyframes draw {from {stroke-dashoffset:700;} to {stroke-dashoffset:0;}}
@media (prefers-reduced-motion:reduce) {* {animation:none !important; transition:none !important;}}
</style>"""

HERO = ('<div class="hero"><h1>MapSaathi</h1>'
        '<p>Better maps start with better checks. Spot a problem, verify it and report what you learn.</p>'
        '<svg class="route" viewBox="0 0 600 44"><path d="M8 32 C90 -4 160 52 260 22 S440 4 590 24"/>'
        '<circle cx="8" cy="32" r="6" fill="#5F8575"/><circle cx="590" cy="24" r="6" fill="#C97B6B"/></svg></div>')


st.set_page_config(page_title="MapSaathi", page_icon="🗺️", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
st.markdown(HERO, unsafe_allow_html=True)


def secret(name, default=None):
    try:
        return st.secrets.get(name, default)
    except FileNotFoundError:
        return default


@st.cache_data(ttl=3600, show_spinner="Scanning the neighbourhood...")
def load_issues(area):
    return find_issues(fetch_elements(area))


@st.cache_data(show_spinner="Getting a second opinion...")
def ai_opinion(record, key, model, provider):
    prompt = (
        "You are a map data quality reviewer. A rule flagged this OpenStreetMap feature. "
        "Using only the data given, reply in JSON with keys verdict (Correct, Wrong or Unsure), "
        "reason (one sentence) and next_step (one sentence). Never invent names or facts.\n" + record
    )
    if provider == "Groq":
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={"model": model, "messages": [{"role": "user", "content": prompt}],
                  "response_format": {"type": "json_object"}},
            timeout=60,
        )
        response.raise_for_status()
        return json.loads(response.json()["choices"][0]["message"]["content"])
    response = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": key},
        json={"contents": [{"parts": [{"text": prompt}]}],
              "generationConfig": {"responseMimeType": "application/json"}},
        timeout=60,
    )
    response.raise_for_status()
    parts = response.json()["candidates"][0]["content"]["parts"]
    return json.loads("".join(p.get("text", "") for p in parts))


area = st.sidebar.selectbox("Choose a neighbourhood", list(AREAS))
try:
    issues = load_issues(area)
except (requests.RequestException, ValueError):
    st.error("The map server is busy. Wait a minute, then reload the page.")
    st.stop()
if issues.empty:
    st.info("No issues found here. Try another area.")
    st.stop()

types = st.sidebar.multiselect("What should we check?", sorted(issues.issue.unique()), sorted(issues.issue.unique()))
view = issues[issues.issue.isin(types)].reset_index(drop=True)
if view.empty:
    st.info("Pick at least one issue type in the sidebar.")
    st.stop()

reviews = st.session_state.setdefault("reviews", {})
a, b, c = st.columns(3)
a.metric("Flags found", len(view))
b.metric("Needs priority", int((view.severity == "High").sum()))
c.metric("Reviewed by you", len(reviews))

with st.expander("New here? See how it works"):
    st.markdown("1. **Explore** the map.\n2. **Verify** a flag using the evidence.\n3. See your results in **Insights**.")
if st.session_state.pop("saved", False):
    st.toast("Verdict recorded. Nice work!", icon="✅")
st.progress(min(len(reviews) / 50, 1.0), text=f"Review goal: {len(reviews)} of 50")

overview, review, report = st.tabs(["Explore", "Verify", "Insights"])

with overview:
    colours = {"High": "#C97B6B", "Medium": "#D3A55C", "Low": "#5F8575"}
    st.map(view.assign(colour=view.severity.map(colours)), latitude="lat", longitude="lon", color="colour", size=12)
    st.caption("Rose is high severity, ochre is medium, sage is low.")
    st.bar_chart(view.issue.value_counts(), color="#7D9BAA")

with review:
    index = st.selectbox("Which flag would you like to investigate?", view.index,
                         format_func=lambda i: f"{view.issue[i]}: {view['name'][i]} ({view.id[i]})")
    row = view.loc[index]
    key_id = f"{row.id}|{row.issue}"
    st.link_button("Inspect on OpenStreetMap", f"https://www.openstreetmap.org/{row.id}")
    st.json(json.loads(row.tags), expanded=False)

    providers = {
        "Groq": (secret("GROQ_API_KEY"), secret("GROQ_MODEL", "openai/gpt-oss-20b")),
        "Gemini": (secret("GEMINI_API_KEY"), secret("GEMINI_MODEL", "gemini-3.8-flash")),
    }
    ready = [name for name, (key, _) in providers.items() if key]
    opinions = st.session_state.setdefault("opinions", {})
    opinion, provider = None, ""
    if not ready:
        st.info("Add GROQ_API_KEY or GEMINI_API_KEY to the app secrets to turn on the AI reviewer.")
    elif st.button("Ask for a second opinion", disabled=len(opinions) >= 20):
        record = json.dumps({"issue": row.issue, "tags": json.loads(row.tags)}, sort_keys=True)
        failures = []
        for name in ready:  # Groq first, then Gemini
            api_key, model = providers[name]
            try:
                answer = ai_opinion(record, api_key, model, name)
                if not isinstance(answer, dict) or answer.get("verdict") not in ("Correct", "Wrong", "Unsure"):
                    raise ValueError("Unexpected reply")
                opinions[key_id] = (name, answer)
                break
            except requests.HTTPError as e:
                failures.append(f"{name} error {e.response.status_code}")
            except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as e:
                failures.append(f"{name}: {type(e).__name__}")
        if key_id not in opinions:
            st.error("No AI reviewer answered. " + "; ".join(failures))
        elif failures:
            st.caption("Switched to the backup reviewer. " + "; ".join(failures))
    if key_id in opinions:
        provider, opinion = opinions[key_id]
        st.success(f"{provider} says {opinion.get('verdict')}. {opinion.get('reason')} Next: {opinion.get('next_step')}")

    with st.form("verdict", clear_on_submit=True):
        verdict = st.radio("What is your call?", ["Correct", "Wrong", "Unsure"], horizontal=True)
        note = st.text_input("What evidence supports it?")
        if st.form_submit_button("Record my verdict"):
            reviews[key_id] = {"id": row.id, "issue": row.issue, "verdict": verdict,
                               "ai_verdict": (opinion or {}).get("verdict", ""),
                               "reviewer": provider if opinion else "", "note": note}
            st.session_state["saved"] = True
            st.rerun()

with report:
    if not reviews:
        st.info("Your insights start with one review. Open Verify and make your first call.")
    else:
        table = pd.DataFrame(reviews.values())
        decided = table[table.verdict != "Unsure"]
        compared = table[table.ai_verdict != ""]
        x, y = st.columns(2)
        x.metric("Rule precision", f"{(decided.verdict == 'Correct').mean():.0%}" if len(decided) else "n/a")
        y.metric("AI agrees with you", f"{(compared.verdict == compared.ai_verdict).mean():.0%}" if len(compared) else "n/a")
        st.dataframe(table, hide_index=True)
        st.download_button("Download reviews (CSV)", table.to_csv(index=False), "reviews.csv")

st.caption("Map data © OpenStreetMap contributors. Reviews last for this session, so download them.")
