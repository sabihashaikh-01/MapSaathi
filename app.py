"""MapSaathi: AI-assisted map data quality review for Hyderabad."""
import json

import pandas as pd
import requests
import streamlit as st

from checks import AREAS, fetch_elements, find_issues
from style import CSS, hero

st.set_page_config(page_title="MapSaathi", page_icon="🗺️", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
st.markdown(hero(), unsafe_allow_html=True)


def secret(name, default=None):
    try:
        return st.secrets.get(name, default)
    except FileNotFoundError:
        return default


@st.cache_data(ttl=3600, show_spinner="Reading the map...")
def load_issues(area):
    return find_issues(fetch_elements(area))


@st.cache_data(show_spinner="Asking the AI reviewer...")
def ai_opinion(record, key, model):
    prompt = (
        "You are a map data quality reviewer. A rule flagged this OpenStreetMap feature. "
        "Using only the data given, reply in JSON with keys verdict (Correct, Wrong or Unsure), "
        "reason (one sentence) and next_step (one sentence). Never invent names or facts.\n" + record
    )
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


area = st.sidebar.selectbox("Area", list(AREAS))
try:
    issues = load_issues(area)
except (requests.RequestException, ValueError):
    st.error("The map server is busy. Wait a minute, then reload the page.")
    st.stop()
if issues.empty:
    st.info("No issues found here. Try another area.")
    st.stop()

types = st.sidebar.multiselect("Issue types", sorted(issues.issue.unique()), sorted(issues.issue.unique()))
view = issues[issues.issue.isin(types)].reset_index(drop=True)
if view.empty:
    st.info("Pick at least one issue type in the sidebar.")
    st.stop()

reviews = st.session_state.setdefault("reviews", {})
a, b, c = st.columns(3)
a.metric("Flags to review", len(view))
b.metric("High severity", int((view.severity == "High").sum()))
c.metric("Reviewed by you", len(reviews))

overview, review, report = st.tabs(["Overview", "Review desk", "Quality report"])

with overview:
    colours = {"High": "#E8837A", "Medium": "#E9B44C", "Low": "#6FA8A0"}
    st.map(view.assign(colour=view.severity.map(colours)), latitude="lat", longitude="lon", color="colour", size=12)
    st.caption("Coral is high severity, amber is medium, teal is low.")
    st.bar_chart(view.issue.value_counts(), color="#8E9BD8")

with review:
    index = st.selectbox("Choose a flag", view.index,
                         format_func=lambda i: f"{view.issue[i]}: {view['name'][i]} ({view.id[i]})")
    row = view.loc[index]
    key_id = f"{row.id}|{row.issue}"
    st.link_button("Inspect on OpenStreetMap", f"https://www.openstreetmap.org/{row.id}")
    st.json(json.loads(row.tags), expanded=False)

    api_key = secret("GEMINI_API_KEY")
    opinions = st.session_state.setdefault("opinions", {})
    if not api_key:
        st.info("Add GEMINI_API_KEY to the app secrets to turn on the AI reviewer.")
    elif st.button("Get AI opinion", disabled=len(opinions) >= 20):
        try:
            record = json.dumps({"issue": row.issue, "tags": json.loads(row.tags)}, sort_keys=True)
            opinions[key_id] = ai_opinion(record, api_key, secret("GEMINI_MODEL", "gemini-3.8-flash"))
        except (requests.RequestException, ValueError, KeyError, IndexError):
            st.error("The AI reviewer did not answer. Check the key and model name, or try again shortly.")
    opinion = opinions.get(key_id)
    if opinion:
        st.success(f"AI says {opinion.get('verdict')}. {opinion.get('reason')} Next: {opinion.get('next_step')}")

    with st.form("verdict", clear_on_submit=True):
        verdict = st.radio("Your verdict", ["Correct", "Wrong", "Unsure"], horizontal=True)
        note = st.text_input("Evidence or reason")
        if st.form_submit_button("Save review"):
            reviews[key_id] = {"id": row.id, "issue": row.issue, "verdict": verdict,
                               "ai_verdict": (opinion or {}).get("verdict", ""), "note": note}
            st.rerun()

with report:
    if not reviews:
        st.info("Save a review in the Review desk and your results appear here.")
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
