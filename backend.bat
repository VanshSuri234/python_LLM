pip install -r requirements.txt
REM Set your GROQ_API_KEY here or in your environment variables
uvicorn app.main:app --reload --port 8000