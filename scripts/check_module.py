"""Check module data"""
import sys
sys.path.insert(0, '.')

from app.db import engine
from app.models import Module, LearningObjective
from sqlmodel import Session, select

with Session(engine) as db:
    m = db.get(Module, 1)
    print(f'Module: {m.name}')
    
    los = db.exec(select(LearningObjective).where(LearningObjective.module_id == 1)).all()
    print(f'Learning Objectives: {len(los)}')
    
    if los:
        print('\nAll learning objectives:')
        for i, lo in enumerate(los, 1):
            print(f'  {i}. {lo.text}')
