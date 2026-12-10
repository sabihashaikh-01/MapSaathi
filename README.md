# MapSaathi
AI-assisted map data quality review for Hyderabad, using OpenStreetMap.

Rules flag problems, an AI model gives a second opinion, and a human makes the final call.

## Run
    pip install -r requirements.txt
    python -m streamlit run app.py

For the AI reviewer, create `.streamlit/secrets.toml` containing `GEMINI_API_KEY = "your-key"`.

## Review guideline
- Correct: evidence shows the data is missing or duplicated.
- Wrong: the flag does not apply (for example, a lane with no real name).
- Unsure: it cannot be verified. Never guess.

## Limits
Rules are simple heuristics. The AI sees only map tags, not the ground, so it can be wrong. Nothing is edited in OpenStreetMap.
