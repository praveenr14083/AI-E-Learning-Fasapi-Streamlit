from pydantic import BaseModel


class AskQuestionSchema(BaseModel):
    question: str


class LearningSchema(BaseModel):
    topic: str
