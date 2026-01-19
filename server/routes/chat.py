from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database.depends import get_db
from services.chat import (
    ask_question,
    get_chat_history,
    generate_learning_material,
    generate_practice_questions,
)
from schemas.chat import AskQuestionSchema, LearningSchema

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/ask-doubt")
def ask_question_route(req: AskQuestionSchema, db: Session = Depends(get_db)):
    return ask_question(req_question=req.question, db=db)


@router.get("/history")
def get_chat_history_route(db: Session = Depends(get_db)):
    return get_chat_history(db=db)


@router.post("/learning/syllabus")
def generate_syllabus_route(req: LearningSchema):
    syllabus = generate_learning_material(req.topic)
    return {"topic": req.topic, "syllabus": syllabus}


@router.post("/learning/mcq")
def generate_mcq_route(req: LearningSchema):
    try:
        mcq = generate_practice_questions(req.topic)
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    return mcq
