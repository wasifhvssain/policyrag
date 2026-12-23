from app.ingestion.chunker import chunks, unique_documents
# from .. import db
from app.database import db
from collections import defaultdict
from sentence_transformers import SentenceTransformer
import requests
from app.guardrails.input_guardrails import is_suspicious_content
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# chunks come here 
# first try printing some chunks
# chunks[x]['content']
# for document in unique_documents:
#     db.ingest_document_transactionally(document)

def generate_embedding(conn):
    rows = conn.execute(
        """
        select id, content from chunks where embedding is null;
    """
    ).fetchall()

    chunk_id_pairs = []
    for row in rows:
        embedding = model.encode(row[1]).tolist() #encode the chunk
        chunk_id_pairs.append((embedding, row[0]))

    
    for embedding, chunk_id in chunk_id_pairs:
        conn.execute(
            """
            UPDATE chunks
            SET embedding = %s
            WHERE id = %s;
            """,
            (embedding, chunk_id),
        )

    conn.commit()
# how do i get the id of the chunk i am going to insert in?
# with db.get_connection() as conn:
#     generate_embedding(conn)

def retrieve_chunks(conn, question, top_k =5):
    question_emb = model.encode(question).tolist()

    with db.get_connection() as conn:
        top_embeddings = conn.execute(
            """
                SELECT id, document_id, content, embedding <=> %s::vector AS distance
                FROM chunks
                WHERE embedding IS NOT NULL
                ORDER BY embedding <=> %s::vector
                LIMIT %s;
                """,
            (question_emb, question_emb, top_k),
        ).fetchall()

    return [embeddings[0] for embeddings in top_embeddings]

def lexical_search(conn, question, top_k =5):
    results = conn.execute(
            """
            select id, ts_rank(
                to_tsvector('english', content),
                plainto_tsquery('english', %s)
                ) as rank
            from chunks
            where to_tsvector('english', content)
            @@ plainto_tsquery('english',%s)
            order by rank desc
            limit %s;
            """, (question, question, top_k)).fetchall()

    return [result[0] for result in results]

def reciprocal_rank_fusion(vector_results, keyword_results, k=60):
    scores = defaultdict(list)

    for rank, chunk_id in enumerate(vector_results, start=1):
        scores[chunk_id].append(rank)

    for rank, chunk_id in enumerate(keyword_results, start=1):
        scores[chunk_id].append(rank)

    rrf_scores = {}
    for chunk_id, ranks in scores.items():
        rrf_scores[chunk_id] = sum(1 / (k + rank) for rank in ranks)

    # Sort chunk_ids by their RRF score from highest to lowest
    # ranked_results = sorted(rrf_scores.items(), key=lambda item: item[1], reverse=True)
    ranked_results = sorted(rrf_scores.items(), key=lambda item: item[1], reverse=True)
    return ranked_results #
# [22,1,2,4,6] vector [1,3,144] lexical
# go thru the each list, there is a dict, the key is the chunk id, and the values are a list of ranks
# 
def chunk_info_by_id(conn, ids):
    chunks = []
    for id in ids:
        chunk = conn.execute(
            """
            Select id, document_id, content from chunks where id = %s
            """, (id,)
        ).fetchone()
        chunks.append(chunk) 
    return chunks   

def pass_into_llm(conn, ids):
    retrieved_chunks = chunk_info_by_id(conn, ids)
    context_blocks = []
    sources = []
    for chunk in retrieved_chunks:
        chunk_id, document_id, text = chunk[0], chunk[1], chunk[2]

        context_blocks.append(f"Chunk ID: {chunk_id} | Document ID: {document_id} \n{text}")
        sources.append({"chunk_id": chunk_id,"document_id": document_id})

    context = "\n\n".join(context_blocks)
    # context = "\n\n".join(
    # f"[Document ID: {chunk[1]} | Chunk ID: {chunk[0]}]\n"
    # f"{chunk[2]}"
    #     for chunk in retrieved_chunks
    # )
    return context, sources

def bind(conn, question): # tuple of chunk_id, rrf_score
    lex_ranks = lexical_search(conn, question)
    vector_ranks = retrieve_chunks(conn, question)
    return reciprocal_rank_fusion(vector_ranks, lex_ranks)


def generate_answer(question, context):
    # given the context and the question, generate an answer
    rag_prompt = f"""Answer the question based ONLY on the following context. If the answer is not in the context, say 'I don't know'.
    <content>
    {context}
    </content>

    Question: {question}
    """
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model":"llama3.2:1b",
            "prompt": rag_prompt,
            "stream": False,
            "options": {"temperature": 0.0}
        }
    )
    return response

def validate_chunks(contexts, sources):
    # chunk is kinda misleading, maybe rename it to context_list
    # context = [chunk[2] for chunk in contexts]
    safe_chunks = []
    safe_sources = []
    for idx, context in enumerate(contexts):
        if not is_suspicious_content(context):
            safe_chunks.append(context)
            safe_sources.append(sources[idx])
    if not safe_chunks:
        return "I don't know", []
    
    return safe_chunks, safe_sources

def ask_llm(question):
    with db.get_connection() as conn:
        # question =  "Who was Destiny's Child managed by?"
        embeds = bind(conn, question)
        # print(f'this is embeds stucture {embeds}')
        chunk_list = [embed[0] for embed in embeds]
        context, sources = pass_into_llm(conn,chunk_list)
        safe_chunks, safe_sources = validate_chunks(context, sources)
        # print(generate_answer(question, context))
        answer = generate_answer(question, safe_chunks).json()['response']
        return answer, safe_sources
        # print(chunk_list)
