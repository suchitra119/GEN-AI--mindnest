# MindNest
**AI-Powered Knowledge Retention and Personalized Learning Predictor**  
*Learn it. Remember it. Master it.*

MindNest is a student-friendly full-stack web application that helps learners log studied topics, track memory retention using an Ebbinghaus-inspired forgetting curve, identify topics at risk of being forgotten, generate AI-powered topic-wise quizzes, and follow personalized spaced-repetition revision plans powered by Google Gemini.

---

## Features

1. **My Learning:** Log studied topics with subject, study date, quiz score (0–100%), confidence level (1–5), and personal notes. Filter, search, edit, mark revised, or delete topics anytime.
2. **Dashboard:** View key learning metrics, topic retention bar charts, quiz score progress trends, and urgent topics needing review today.
3. **Retention Analysis:** Visualize a 14-day projected forgetting curve (*Without Revision* vs. *If Revised Today*) and run personalized Gemini AI retention coaching on any topic.
4. **AI Quiz Studio:** Generate topic-wise Easy, Medium, or Hard multiple-choice quizzes using Google Gemini, auto-grade answers with explanations, and log quiz history.
5. **Revision Recommendations:** View a prioritized spaced-repetition schedule showing exact recommended revision dates along with an AI-personalized daily study plan.

---

## Technology Stack

- **Frontend:** Streamlit, Plotly, Pandas
- **Backend:** FastAPI, Uvicorn, Pydantic
- **Database:** SQLite (`data/mindnest.db`)
- **AI Engine:** Google Gemini API (`google-genai`, `gemini-3.5-flash-lite`)
- **Testing:** Pytest, FastAPI `TestClient` (`httpx`)

---

## Project Structure

```text
mindnest/
├── .env.example                    # Safe template for environment variables
├── .gitignore                      # Keeps .env, venv, and local DBs private
├── requirements.txt                # Python dependencies
├── README.md                       # Project documentation
├── assets/
│   └── mindnest_logo.*             # MindNest brand logo (.png / .jpg / .webp)
├── data/
│   └── mindnest.db                 # Auto-created SQLite database
├── backend/
│   ├── __init__.py
│   ├── config.py                   # Loads .env settings safely
│   ├── models.py                   # Pydantic validation schemas
│   ├── database.py                 # SQLite tables and CRUD operations
│   ├── retention_engine.py         # Forgetting curve & spaced repetition math
│   ├── gemini_service.py           # Google Gemini AI service + offline fallback
│   └── main.py                     # FastAPI REST API server
├── frontend/
│   ├── __init__.py
│   ├── api_client.py               # HTTP client connecting Streamlit to FastAPI
│   ├── styles.py                   # MindNest branding, logo loader & custom CSS
│   ├── app.py                      # Main Streamlit navigation entry point
│   └── views/
│       ├── __init__.py
│       ├── dashboard.py
│       ├── my_learning.py
│       ├── retention_analysis.py
│       ├── ai_quiz.py
│       └── revision_recommendations.py
└── tests/
    ├── __init__.py
    ├── test_retention_engine.py    # Unit tests for retention math
    └── test_api.py                 # Integration tests for FastAPI endpoints
```

---

## Setup & Installation

### 1. Prerequisites
- **Python 3.11 or higher**
- A free **Google Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey)

### 2. Create & Activate a Virtual Environment
Open a terminal inside the `mindnest/` folder:

**Windows (PowerShell):**
```powershell
python -m venv venv
venv\Scripts\activate
```

**Mac / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables (API Key Safety)
1. Copy `.env.example` and rename the copy to `.env` inside `mindnest/`.
2. Open `.env` and replace the placeholder with your real Google Gemini API key:
   ```env
   GEMINI_API_KEY=your_real_gemini_api_key_here
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```
3. **Important:** Never share `.env` or commit it to GitHub. Only `.env.example` should be included in project submissions.

---

## How to Run MindNest

You need **two terminals** inside the `mindnest/` folder with `(venv)` activated:

### Terminal 1 — Start the FastAPI Backend
```bash
uvicorn backend.main:app --reload
```
- Backend API: `http://127.0.0.1:8000`
- Interactive API Docs (Swagger UI): `http://127.0.0.1:8000/docs`

### Terminal 2 — Start the Streamlit Frontend
```bash
streamlit run frontend/app.py
```
- Website URL: `http://localhost:8501`

---

## Running Automated Tests

From the `mindnest/` root folder with `(venv)` active:
```bash
pytest -v
```

---

## Project Submission Checklist
- [x] Include `.env.example` (without real API keys)
- [x] Exclude `.env`, `venv/`, `__pycache__/`, and personal `data/*.db`
- [x] Confirm `pytest -v` passes all unit and API tests
- [x] Verify both FastAPI and Streamlit start cleanly from `mindnest/`