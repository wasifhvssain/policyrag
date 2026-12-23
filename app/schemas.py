from pydantic import BaseModel, Field
from typing import Literal, List 
class AskRequest(BaseModel):
    question: str = Field(min_length = 3, max_length=1000)
    user_id: str = Field(min_length = 1, max_length=100)

class SourceRef(BaseModel):
    chunk_id: int
    document_id: int

class AskResponse(BaseModel):
    answer: str
    sources: List[SourceRef]
    confidence: Literal["low", "medium", "high"]