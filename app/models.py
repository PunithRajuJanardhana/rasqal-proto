from typing import List, Optional
from sqlmodel import Field, SQLModel, Relationship
from enum import Enum
from sqlalchemy import Column, Boolean
from sqlalchemy.dialects.sqlite import JSON
from datetime import datetime

class QuestionType(str, Enum):
    MCQ = "MCQ"
    TRUE_FALSE = "TRUE_FALSE"

class Module(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    objectives: List["LearningObjective"] = Relationship(back_populates="module")
    questions: List["Question"] = Relationship(back_populates="module")
    contents: List["ModuleContent"] = Relationship(back_populates="module")

class LearningObjective(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    module_id: int = Field(foreign_key="module.id")
    text: str
    module: Optional[Module] = Relationship(back_populates="objectives")
    questions: List["Question"] = Relationship(back_populates="objective")

class Question(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    text: str
    question_type: QuestionType
    choices: Optional[List[str]] = Field(default=None, sa_column=Column(JSON))
    used: bool = Field(default=False, sa_column=Column(Boolean, default=False))
    correct_answer: Optional[str] = None
    objective_text: Optional[str] = None
    module_id: Optional[int] = Field(default=None, foreign_key="module.id")
    objective_id: Optional[int] = Field(default=None, foreign_key="learningobjective.id")
    module: Optional[Module] = Relationship(back_populates="questions")
    objective: Optional[LearningObjective] = Relationship(back_populates="questions")


class ModuleContent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    module_id: int = Field(foreign_key="module.id")
    title: Optional[str] = None
    content_text: str
    source: Optional[str] = None
    difficulty: Optional[int] = None
    tags: Optional[str] = None
    created_at: Optional[datetime] = Field(default_factory=datetime.utcnow)
    module: Optional[Module] = Relationship(back_populates="contents")
