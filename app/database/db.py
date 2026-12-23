import psycopg
from pgvector.psycopg import register_vector
from app.ingestion import chunker

DB_URL = "postgresql://postgres:psql0809@127.0.0.1:5433/rag"

def get_connection():
    conn = psycopg.connect(DB_URL, autocommit= True)
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    register_vector(conn)
    return conn

def init_db():
    with get_connection() as conn: 
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents(
                id SERIAL PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS chunks(
                id SERIAL PRIMARY KEY,
                document_id INT REFERENCES documents(id) ON DELETE CASCADE,               
                content TEXT NOT NULL,
                embedding vector(384)
            );
        """)

# cur.execute("Insert into documents (content)")


def insert_document(conn, title, content):
    result = conn.execute(
        """
        INSERT INTO documents (title, content)
        VALUES (%s, %s)
        RETURNING id;
        """,
        (title, content)
    )

    return result.fetchone()[0]

def insert_chunks(conn, document_id, chunks):
    for chunk in chunks:
        conn.execute(
            """
            INSERT INTO chunks (document_id, content)
            VALUES (%s, %s);
            """,
            (document_id, chunk["chunk"])
        )


def ingest_document(conn,  document):
    document_id = insert_document(
        conn,
        document['title'],
        document['content']
    )

    insert_chunks(conn, document_id, document["chunks"])

    return document_id

def ingest_document_transactionally(document):
    with get_connection() as conn:
        return ingest_document(conn, document)

if __name__ == "__main__":
    # init_db()
    # print("Database and table initialized.")
    print(chunker.unique_documents[56])
    print(chunker.chunks[56])

