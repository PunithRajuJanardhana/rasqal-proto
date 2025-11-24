"""Simple script to clear questions without importing app modules"""
import sqlite3

db_path = "rasqal_new.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Delete all questions
cursor.execute("DELETE FROM question")
count = cursor.rowcount
conn.commit()
conn.close()

print(f"✅ Deleted {count} questions from the database")
