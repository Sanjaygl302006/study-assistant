from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from mysql.connector import Error
from database import get_db

app = FastAPI(title="AI Personal Study Assistant", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def home():
    return {"message": "AI Study Assistant API is running"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/subjects")
def get_subjects():
    try:
        db = get_db()
        cursor = db.cursor()
        cursor.execute("SELECT DISTINCT subject FROM questions ORDER BY subject")
        subjects = [row[0] for row in cursor.fetchall()]
        return subjects
    except Error as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}")
    finally:
        if 'cursor' in locals(): cursor.close()
        if 'db' in locals() and db.is_connected(): db.close()

@app.get("/questions")
def get_questions(subject: str = Query(default="Science"), limit: int = Query(default=20, ge=1, le=100)):
    try:
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, subject, question, correct_answer, explanation "
            "FROM questions WHERE subject=%s ORDER BY id LIMIT %s",
            (subject, limit),
        )
        return cursor.fetchall()
    except Error as exc:
        raise HTTPException(status_code=500, detail=f"Database error: {exc}")
    finally:
        if 'cursor' in locals(): cursor.close()
        if 'db' in locals() and db.is_connected(): db.close()
