# 🗺️ MapSaathi

**Better maps start with better checks.**
AI-assisted quality review for OpenStreetMap data in Hyderabad.

### 👉 [Try the live app](https://mapsaathi-dqfuqkfhmfx69jbym8cmnn.streamlit.app/)

## What it does
- 🔍 **Flags** missing names, opening hours, speed limits and possible duplicates
- 🗺️ **Maps** issues across Madhapur, Gachibowli and Ameerpet by severity
- 🤖 **Gets a second opinion** from Groq, with Gemini as automatic backup
- ✅ **Keeps a human in charge** of every recorded verdict
- 📊 **Reports** rule precision and AI agreement, with CSV export

## How it works
`OpenStreetMap data → Quality rules → AI opinion → Human verdict → Report`

## Built with
Python, Streamlit, pandas, Overpass API, Groq API, Gemini API

## Run locally
```bash
pip install -r requirements.txt
python -m streamlit run app.py
```

Create `.streamlit/secrets.toml` (never commit it):
```toml
GROQ_API_KEY = "your-groq-key"
GEMINI_API_KEY = "your-gemini-key"
```

## Review guideline
| Verdict | When to use it |
|---|---|
| Correct | Evidence shows the data is missing or duplicated |
| Wrong | The flag does not apply, such as a lane with no real name |
| Unsure | It cannot be verified, so don't guess |

## Limitations
- Rules are simple heuristics and can raise false flags.
- The AI sees only the issue and map tags, so it can be wrong.
- Reviews last for one session. Download the CSV to keep them.
- Nothing is edited in OpenStreetMap.

## Connect
[LinkedIn]([PASTE-YOUR-LINKEDIN-LINK](https://www.linkedin.com/in/sabiha-shaikh-ss06/))

---
Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)
