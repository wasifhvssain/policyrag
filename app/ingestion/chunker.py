# from load_dataset import dataset_1000
import hashlib
import json

# print(dataset_1000[0]["title"])
# print(dataset_1000[0]["context"])
#

def chunkify(content) -> list[dict]:
    length = len(content)
    start = 0
    end = start + 500
    chunk_no = 0
    chunks = []
    while True:
        if end < length:
            chunk = content[start:end]
            chunks.append({"chunk no.": chunk_no, "chunk": chunk})
            chunk_no += 1
            start += 400
            end = start + 500
        else:
            chunk = content[start:length]
            chunks.append({"chunk no.": chunk_no, "chunk": chunk})
            break

    return chunks

seen = set()
unique_documents = []
document_id = 0
with open("data1000.jsonl", "r", encoding = 'utf-8') as f:
    for line in f:
        line = json.loads(line)
        # print(line)
        hash = hashlib.sha256(line["context"].encode("utf-8")).hexdigest()

        # chunks = []
        if hash not in seen:
            seen.add(hash)
            chunks = chunkify(line["context"])
            unique_documents.append({"document_id": document_id, "title": line["title"], "content": line["context"], "chunks":chunks})
            document_id += 1

