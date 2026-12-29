"""Import the SciQ training split into MySQL. Run once; avoid duplicate imports."""
from datasets import load_dataset
from database import get_db

def main():
    dataset = load_dataset("allenai/sciq", split="train")
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT COUNT(*) FROM questions WHERE subject='Science'")
    if cursor.fetchone()[0] > 3:
        print("Science questions already exist. Skipping import to avoid duplicates.")
        cursor.close()
        db.close()
        return

    sql = """INSERT INTO questions
        (subject, question, correct_answer, explanation)
        VALUES (%s, %s, %s, %s)"""
    rows = [
        ("Science", item["question"], item["correct_answer"], item.get("support", ""))
        for item in dataset
    ]
    cursor.executemany(sql, rows)
    db.commit()
    print(f"Imported {len(rows)} SciQ questions.")
    cursor.close()
    db.close()

if __name__ == "__main__":
    main()
