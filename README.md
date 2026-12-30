# Dimaag Arcade — Trivia Content Engine

A swipe-based Indian trivia game built with Streamlit and the Gemini REST API. Players pick a topic (Cricket, Bollywood, Chess, Indian Space Programme) or play a balanced **Mixed Bag**, rate questions with 👍/👎 or swipe gestures, and get fresh, dynamically generated rounds every time.

## Features
- **Live Question Generation:** Generates 8 multiple-choice trivia questions per round directly from the Gemini API (no hardcoded question banks).
- **Dynamic Model Discovery & Fallback:** Automatically queries `/v1beta/models` to find active `generateContent` models enabled on the API key, skips deprecated or overloaded models (`404`, `429`, `500`, `503`, `504`), and caches the working model for fast subsequent rounds.
- **Balanced Mixed Bag:** Forces an even mix of Cricket, Bollywood, Chess, and ISRO questions when playing Mixed Bag.
- **Player Feedback Loop:** Tracks liked, disliked, and previously asked questions per session to steer future rounds and avoid repeats (capped to the latest history window to keep prompts lean).
- **Responsive Arcade UI:** Custom HTML/JS/Canvas frontend with a fixed `100vh`/`100dvh` viewport, interactive 3D pixel marigold toran, synchronized rickshaw animation with live speech bubbles, and confetti on right answers.

## What Broke & What Was Improved
- **Retired Model `404`s & `503` Spikes:** Replaced the OpenAI-compatibility wrapper and hardcoded model names (`gemini-2.0-flash`, `gemini-2.5-flash-lite`) with direct Gemini REST calls, automatic model discovery, and status-code fallback across transient errors.
- **Silent Question Drops & Truncation:** Increased `maxOutputTokens` to `4096` and added markdown-fence stripping, option deduplication, and case/letter-prefix-tolerant answer matching.
- **UI Hint Leakage:** Removed the sub-topic badge next to the question counter so players aren't tipped off before answering.
- **Layout & Animation Sync:** Fixed viewport overflow/clipping issues on desktop and mobile, and synchronized standing and seated sprite speech bubbles across the auto-rickshaw cycle.

## Project Structure
```text
trivia-content-engine/
├── app.py                  # Streamlit host, session state, and custom icon generator
├── engine.py               # Gemini REST API client, model discovery, and JSON parser
├── evaluate.py             # Evaluation script comparing v1 vs v2 with an LLM judge
├── requirements.txt        # Python dependencies
└── frontend/
    └── index.html          # Responsive arcade UI, marigold toran, and road animation
