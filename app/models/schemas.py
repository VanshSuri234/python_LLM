from pydantic import BaseModel
from typing import List, Optional

class UploadResponse(BaseModel):
    filename: str
    status: str
    message: str

class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    question: str
    history: List[Message] = []
    top_k: int = 5

class RetrievedChunk(BaseModel):
    score: float
    filename: str
    page_no: int
    chunk_id: int
    text_snippet: str

class ChatAnswer(BaseModel):
    answer: str
    sources: List[RetrievedChunk]
    refused: bool = False
    reasoning: Optional[str] = None
