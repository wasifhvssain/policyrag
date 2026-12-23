from fastapi import  APIRouter, HTTPException
from .. import schemas
from ..schemas import AskResponse, AskRequest
from app.ingestion.embeddings import ask_llm
from app.guardrails.input_guardrails import validate_input
from app.guardrails.output_validation import run_output_guardrails

# app = FastAPI() # draws parallels with app = express()
router = APIRouter()

@router.post("/ask/", status_code = 200, response_model = AskResponse) # good to specify the return, as response model
async def ask(ask_request: AskRequest):
    if not validate_input(ask_request.question):
        raise HTTPException(400, "Your question violates our input policy.")
    retrieved_answer, sources = ask_llm(ask_request.question)
    answer, sources = run_output_guardrails(retrieved_answer, sources)
    payload = {
        "answer": answer,
        "sources": sources,
        "confidence": "low"       
    }
    run_output_guardrails(payload)