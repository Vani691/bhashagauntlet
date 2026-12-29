# BhashaGauntlet

**Multilingual Expressive TTS Stress-Test Arena** built for the Sarvam Year-End Hackathon (**Beta Testers** track).

Compare Sarvam's expressive **Beta TTS Model (Preview)** side-by-side against **Bulbul v4 Flash** across **11 Indian languages**, with:

- **Zero-credit pre-flight tag linter** validating all 12 official emotion & sound tags, native-script reminders, `<whisper>` fade warnings, and the 500-character limit.
- **Auto-chunking & WAV stitching** for scripts over 500 characters (repeats active opening emotion tag per chunk).
- **Sarvam 105B Auto-Direct** to turn plain/Romanized prompts into expressive, native-script scripts.
- **Multi-take generation (1–3 takes)** for harder tags (`[CRY]`, `[COUGH]`, `<lust>`).
- **Request ID & Warnings Inspector** + **SQLite Feedback Logger** with one-click Markdown/CSV report export.

## Stack

- **Backend:** Python, FastAPI, `sarvamai==0.1.54a1`
- **Frontend:** Next.js 14 (App Router), TypeScript, Tailwind CSS

## Quick Start

### 1. Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # Add your SARVAM_API_KEY
uvicorn main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## Environment Safety

Keep your `SARVAM_API_KEY` and `BETA_TTS_MODEL` inside `backend/.env` (excluded via `.gitignore`). Never commit `.env` files to a public repository.

## Note on AI Audio

All generated audio clips are AI-generated. Always label AI-generated voices clearly when sharing publicly.
