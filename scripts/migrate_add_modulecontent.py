"""Migration script to add ModuleContent table to existing database."""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from sqlmodel import SQLModel
from app.models import Module, LearningObjective, Question, ModuleContent
from app.db import engine

print("Creating ModuleContent table if it doesn't exist...")
print(f"Using database: {engine.url}")
SQLModel.metadata.create_all(engine)
print("Migration complete! ModuleContent table is ready.")
