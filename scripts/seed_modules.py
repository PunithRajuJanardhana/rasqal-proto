import sys, os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from sqlmodel import delete, select
from app.db import create_db_and_tables, get_session
from app.models import Module, LearningObjective, Question, QuestionType
from app.gen_llm import generate_mcq_from_lo

def run():
    create_db_and_tables()
    session = next(get_session())
    # clear existing
    try:
        session.exec(delete(LearningObjective))
        session.exec(delete(Module))
        session.exec(delete(Question))
        session.commit()
    except Exception:
        pass

    m1 = Module(name="Concurrency & Threads")
    m2 = Module(name="Networking Basics")
    m3 = Module(name="Software Testing")
    session.add_all([m1, m2, m3])
    session.commit()

    los = [
        LearningObjective(module_id=m1.id, text="Explain race conditions and mutual exclusion."),
        LearningObjective(module_id=m1.id, text="Describe deadlocks and avoidance strategies."),
        LearningObjective(module_id=m2.id, text="Understand TCP three-way handshake."),
        LearningObjective(module_id=m2.id, text="Compare UDP and TCP use-cases."),
        LearningObjective(module_id=m3.id, text="Apply unit testing and test doubles."),
    ]
    session.add_all(los)
    session.commit()
    # create 50 deterministic MCQs per module (4 choices each)
    modules = session.exec(select(Module)).all()
    for mod in modules:
        # pick learning objectives for assignment
        mod_los = session.exec(select(LearningObjective).where(LearningObjective.module_id == mod.id)).all()
        for i in range(50):
            lo = mod_los[i % len(mod_los)] if mod_los else None
            # Use local deterministic generator to produce a natural stem and choices
            stem, choices, correct = ("Placeholder question", ["Option A","Option B","Option C","Option D"], "Option A")
            if lo:
                try:
                    stem, choices, correct = generate_mcq_from_lo(lo.text)
                    # slightly vary the stem to avoid uniform phrasing
                    variants = ["Which of the following is the best answer?", "Select the most appropriate option.", "Choose the single best answer."]
                    stem = f"{stem.strip()}\n\n{variants[i % len(variants)]}"
                except Exception:
                    stem = f"{mod.name} - Q{i+1}: {lo.text}"
                    choices = [f"{lo.text} - concept", f"Common misconception about {lo.text}", f"Not related to {lo.text}", f"Another distractor"]
                    correct = choices[0]
            else:
                stem = f"{mod.name} - Q{i+1}: General question"
                choices = [f"Answer {j+1}" for j in range(4)]
                correct = choices[0]
            q = Question(text=stem, question_type=QuestionType.MCQ, choices=choices, correct_answer=correct, objective_text=(lo.text if lo else None), module_id=mod.id, objective_id=(lo.id if lo else None))
            session.add(q)
        session.commit()
    print("Seeded modules & learning objectives (new).")

if __name__ == '__main__':
    run()
