import re

def validate_structure(answer, sources) -> tuple[bool, str | dict]:
    """
    
    """
    # 1. Check 'answer'
    if not isinstance(answer, str) or not answer.strip():
        return False, "Empty or invalid 'answer' field."

    # 2. Check 'sources'
    if not isinstance(sources, list):
        return False, "Unexpected structure: 'sources' must be a list."
    return True

import json
import requests

def validate_grounding(
    answer_text: str, 
    retrieved_chunks: list[dict], 
    ollama_url: str = "http://localhost:11434/api/chat",
    judge_model: str = "llama3.2:1b"
) -> tuple[bool, str]:
    """
    Uses a fast local LLM call to verify that the answer does not contradict
    or add unsupported claims beyond the retrieved chunks.
    """
    formatted_context = "\n".join(
        f"[{chunk['chunk_id']}]: {chunk['content']}" for chunk in retrieved_chunks
    )

    judge_prompt = f"""You are a strict fact-checking evaluator. 
Compare the ANSWER against the CONTEXT. 
Determine if every claim in the ANSWER is directly supported by the CONTEXT.
If the ANSWER introduces names, dates, or facts not present in the CONTEXT (or contradicts it), mark supported as false.

CONTEXT:
{formatted_context}

ANSWER:
{answer_text}

Respond ONLY in valid JSON with two keys:
{{"supported": boolean, "reason": "short explanation"}}"""

    response = requests.post(
        ollama_url,
        json={
            "model": judge_model,
            "messages": [{"role": "user", "content": judge_prompt}],
            "format": "json",
            "stream": False,
            "options": {"temperature": 0.0}  # Deterministic evaluation
        },
        timeout=15
    )
    response.raise_for_status()
    
    result_text = response.json()["message"]["content"]
    verdict = json.loads(result_text)

    if not verdict.get("supported", False):
        return False, f"Grounding failed: {verdict.get('reason', 'Unsupported claim.')}"

    return True, "Answer is grounded."

def validate_citations(answer_text: str, allowed_chunk_ids: set[int]) -> tuple[bool, str]:
    """
    Ensures every cited [ID] in the answer exists in allowed_chunk_ids.
    """
    # Matches patterns like, [33], [ 9 ]
    raw_citations = re.findall(r"\[\s*(\d+)\s*\]", answer_text)
    cited_ids = {int(cid) for cid in raw_citations}

    # Find any cited IDs that were not in the retrieved context
    hallucinated_ids = cited_ids - allowed_chunk_ids

    if hallucinated_ids:
        return False, f"Hallucinated citations detected: {sorted(hallucinated_ids)}"

    return True, "Citations valid."

# def run_output_guardrails(ollama_payload: dict, retrieved_chunks: list[dict]) -> dict:
#     # 1. Structure check (Instant)
#     ok, result = validate_response_structure(ollama_payload)
#     if not ok:
#         return {"passed": False, "failed_check": "structure", "error": result}

#     answer_text = result['answer']
#     allowed_ids = {chunk["chunk_id"] for chunk in retrieved_chunks}

#     # 2. Citation check (Instant)
#     ok, msg = validate_citations(answer_text, allowed_ids)
#     if not ok:
#         return {"passed": False, "failed_check": "citations", "error": msg}

#     return {"passed": True, "answer": answer_text}

def run_output_validation(answer, safe_chunks):
    ok = validate_structure(answer, safe_chunks)
    if not ok:
        return {"passed": False, "failed_check": "structure"}

    