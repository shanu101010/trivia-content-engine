# Trivia content engine

Generates trivia, checks it with a blind LLM judge, and adapts to player ratings.

## Run
    pip install -r requirements.txt
    export GEMINI_API_KEY=your_key   # free from Google AI Studio
    python evaluate.py
    streamlit run app.py

## Versions
- v1: questions from model memory
- v2: questions grounded in a Wikipedia article

## Results (fill in from your own run)
| Version | Judge pass | Human pass |
|---|---|---|
| v1 | | |
| v2 | | |

Limits: the judge is an LLM and reads the same source as v2, which may favour v2.
Hand-label `human_pass` in results.csv to check it. Ratings last one session.
