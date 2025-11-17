from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import select
from typing import List
import os
import random
import logging

from .db import create_db_and_tables, get_session
from .models import Module, LearningObjective, Question, QuestionType, ModuleContent
from .gen_llm import llm_mcq_for_objectives, generate_mcq_from_lo, generate_mcq_from_content
from fastapi import Form

app = FastAPI(title="RASQAL MVP (new)")
templates = Jinja2Templates(directory="app/templates")
logger = logging.getLogger("app.main")

@app.on_event("startup")
def on_startup():
    create_db_and_tables()

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/modules/select", response_class=HTMLResponse)
def select_module(request: Request, session=Depends(get_session)):
    mods = session.exec(select(Module).order_by(Module.id)).all()
    return templates.TemplateResponse("modules.html", {"request": request, "modules": mods})

@app.get("/modules/{module_id}/generate", response_class=HTMLResponse)
def generate_questions(request: Request, module_id: int, count: int = 5, session=Depends(get_session)):
    logger.info(f"generate_questions called: module_id={module_id}, count={count}")
    mod = session.get(Module, module_id)
    if not mod:
        raise HTTPException(status_code=404, detail="Module not found")
    
    # Use deterministic local generator (no LLM calls - works offline)
    los = session.exec(select(LearningObjective).where(LearningObjective.module_id == module_id)).all()
    if not los:
        raise HTTPException(status_code=400, detail="No learning objectives for module")
    
    # Collect existing stems to avoid duplicates (also store normalized tokens)
    existing_qs = session.exec(select(Question).where(Question.module_id == module_id)).all()
    existing_stems = { (q.text or "").strip() for q in existing_qs }
    # normalized forms for similarity checking
    from .gen_llm import normalize_text, is_similar
    existing_norms = [normalize_text(s) for s in existing_stems if s]
    logger.info(f"Generating for module {module_id}, existing: {len(existing_qs)}, avoiding: {len(existing_stems)}")
    
    created = []
    # Prefer content-based generation if module has content entries
    contents = session.exec(select(ModuleContent).where(ModuleContent.module_id == module_id)).all()
    if contents:
        # Attempt to generate up to `count` questions by iterating content pieces
        # and producing multiple unique questions per content when needed.
        made_progress = True
        attempts_per_content = 6
        while len(created) < count and made_progress:
            made_progress = False
            for content in contents:
                if len(created) >= count:
                    break
                for attempt in range(attempts_per_content):
                    stem, choices, correct = generate_mcq_from_content(content.content_text, lo_text=content.title, module_name=mod.name)
                    key = stem.strip()
                    if not key:
                        continue
                    # duplicate check: exact or semantically similar
                    dup = False
                    for en in existing_stems:
                        if not en:
                            continue
                        if key.lower() == en.lower() or is_similar(key, en):
                            dup = True
                            break
                    if dup:
                        logger.debug(f"Skipping duplicate (content): {stem[:50]}...")
                        continue
                    q = Question(
                        text=stem,
                        question_type=QuestionType.MCQ,
                        choices=choices,
                        correct_answer=correct,
                        objective_text=content.title or content.content_text[:120],
                        module_id=module_id,
                        objective_id=None,
                        used=True
                    )
                    session.add(q)
                    session.flush()
                    created.append(q)
                    existing_stems.add(key)
                    made_progress = True
                    logger.info(f"Added question from content {len(created)}/{count}")
                    break
    else:
        # Prepare module-level texts (other LOs) to improve distractor generation
        module_texts = [l.text for l in los]
        for lo in los:
            if len(created) >= count:
                break
            for attempt in range(5):  # Try up to 5 times per learning objective
                if len(created) >= count:
                    break
                stem, choices, correct = generate_mcq_from_lo(lo.text, module_texts=module_texts, module_name=mod.name)
                # semantic duplicate check
                dup = False
                for en in existing_stems:
                    if not en:
                        continue
                    if stem.strip().lower() == en.lower() or __import__('app.gen_llm').gen_llm.is_similar(stem, en):
                        dup = True
                        break
                if dup:
                    logger.debug(f"Skipping duplicate: {stem[:50]}...")
                    continue
                q = Question(
                    text=stem,
                    question_type=QuestionType.MCQ,
                    choices=choices,
                    correct_answer=correct,
                    objective_text=lo.text,
                    module_id=module_id,
                    objective_id=lo.id,
                    used=True
                )
                session.add(q)
                session.flush()
                created.append(q)
                existing_stems.add(stem.strip().lower())
                logger.info(f"Added question {len(created)}/{count}")
                break
    
    logger.info(f"Final: {len(created)} questions created for module {module_id}")
    session.commit()
    return templates.TemplateResponse("generated.html", {"request": request, "module": mod, "questions": created})


@app.get("/admin/module-content", response_class=HTMLResponse)
def admin_add_content_form(request: Request):
    secret_required = bool(os.getenv("ADMIN_SECRET"))
    return templates.TemplateResponse("admin_add_content.html", {"request": request, "secret_required": secret_required})


@app.post("/admin/module-content", response_class=HTMLResponse)
def admin_add_content(request: Request, module_id: int = Form(...), title: str = Form(None), content_text: str = Form(...), admin_secret: str = Form(None), session=Depends(get_session)):
    # Simple protection: require ADMIN_SECRET match if set
    configured = os.getenv("ADMIN_SECRET")
    if configured:
        if not admin_secret or admin_secret != configured:
            return templates.TemplateResponse("admin_add_content.html", {"request": request, "error": "Invalid admin secret", "secret_required": True})
    # validate module exists
    mod = session.get(Module, module_id)
    if not mod:
        return templates.TemplateResponse("admin_add_content.html", {"request": request, "error": f"Module {module_id} not found", "secret_required": bool(configured)})
    mc = ModuleContent(module_id=module_id, title=title, content_text=content_text)
    session.add(mc)
    session.commit()
    return templates.TemplateResponse("admin_add_content.html", {"request": request, "success": f"Inserted content id={mc.id}", "secret_required": bool(configured)})


@app.get("/api/modules/{module_id}/generate_json")
def api_generate_json(module_id: int, count: int = 5, use_llm: bool = False, session=Depends(get_session)):
    """Debug-friendly JSON endpoint that returns selected questions for a module.
    Use this to verify the server-side selection and persistence without templating.
    """
    logger.info(f"api_generate_json called: module_id={module_id}, count={count}")
    mod = session.get(Module, module_id)
    if not mod:
        raise HTTPException(status_code=404, detail="Module not found")
    qs_all = session.exec(select(Question).where(Question.module_id == module_id)).all()

    # If requested, attempt LLM generation first (returns up to `count` unique questions)
    if use_llm:
        logger.info(f"api_generate_json attempting LLM generation for module={module_id}, count={count}")
        los = session.exec(select(LearningObjective).where(LearningObjective.module_id == module_id)).all()
        if not los:
            logger.info("api_generate_json: no learning objectives for module; falling back to seeds")
        else:
            lo_texts = [lo.text for lo in los]
            try:
                candidates = llm_mcq_for_objectives(lo_texts, count=max(count * 3, count + 3))
                existing_stems = { (q.text or "").strip().lower() for q in qs_all }
                out = []
                created = []
                for mcq in candidates:
                    stem = (mcq.get('stem') or "").strip()
                    if not stem:
                        continue
                    if stem.lower() in existing_stems:
                        continue
                    choices = mcq.get('choices') or []
                    answer = mcq.get('answer') or (choices[0] if choices else None)
                    q = Question(text=stem, question_type=QuestionType.MCQ, choices=choices, correct_answer=answer, objective_text=None, module_id=module_id, objective_id=None)
                    session.add(q)
                    session.flush()
                    q.used = True
                    session.add(q)
                    created.append(q)
                    out.append({"id": q.id, "text": q.text, "choices": q.choices, "correct_answer": q.correct_answer})
                    existing_stems.add(stem.lower())
                    if len(out) >= count:
                        break
                session.commit()
                logger.info(f"api_generate_json LLM returned {len(out)} questions for module {module_id}")
                if out:
                    return out
            except Exception as e:
                logger.exception(f"api_generate_json LLM generation failed: {e}")

    # Fall back to seeded question selection if LLM not used or insufficient
    if qs_all:
        unused = session.exec(select(Question).where(Question.module_id == module_id, Question.used == False)).all()
        if len(unused) < count:
            for q in qs_all:
                q.used = False
                session.add(q)
            session.commit()
            unused = session.exec(select(Question).where(Question.module_id == module_id, Question.used == False)).all()
        take = min(count, len(unused))
        selected = random.sample(unused, k=take) if take > 0 else []
        out = []
        for q in selected:
            q.used = True
            session.add(q)
            session.flush()
            out.append({"id": q.id, "text": q.text, "choices": q.choices, "correct_answer": q.correct_answer})
        session.commit()
        logger.info(f"api_generate_json returning {len(out)} questions for module {module_id} from seeds")
        return out

    raise HTTPException(status_code=400, detail="No questions available for module")

@app.get("/modules/{module_id}/questions", response_class=HTMLResponse)
def module_questions(request: Request, module_id: int, session=Depends(get_session)):
    mod = session.get(Module, module_id)
    if not mod:
        raise HTTPException(status_code=404, detail="Module not found")
    qs = session.exec(select(Question).where(Question.module_id == module_id).order_by(Question.id)).all()
    return templates.TemplateResponse("questions.html", {"request": request, "module": mod, "questions": qs})
