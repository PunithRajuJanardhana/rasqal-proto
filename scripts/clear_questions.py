import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from sqlmodel import delete
from app.db import create_db_and_tables, get_session
from app.models import Question


def run():
    create_db_and_tables()
    session = next(get_session())
    try:
        session.exec(delete(Question))
        session.commit()
        print("All questions deleted from the database.")
    except Exception as e:
        print("Failed to delete questions:", e)


if __name__ == '__main__':
    run()
