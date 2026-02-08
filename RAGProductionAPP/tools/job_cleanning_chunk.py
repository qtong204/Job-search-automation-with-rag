import uuid
from tools.job_searcher import search_jobs
from tools.data_loader import embed_texts
from qdrant_storage.vector_db import QdrantStorage

# Chunking parameters
MAX_CHUNK_TOKENS = 500
OVERLAP_TOKENS = 50

def simple_tokenizer(text):
    return text.split()

def split_text(text, max_tokens=MAX_CHUNK_TOKENS, overlap=OVERLAP_TOKENS):
    tokens = simple_tokenizer(text)
    chunks = []
    start = 0
    while start < len(tokens):
        end = min(start + max_tokens, len(tokens))
        chunks.append(" ".join(tokens[start:end]))
        if end == len(tokens):
            break
        start = end - overlap
    return chunks

def chunk_job(job):
    company = job.get("employer_name") or "Unknown Company"
    title = job.get("job_title") or "Unknown Role"
    location = job.get("job_location") or "Unknown Location"
    description = job.get("job_description") or ""

    chunks = []

    # Overview chunk
    overview_text = description.split("Role Description")[0] if "Role Description" in description else description
    for c in split_text(overview_text.strip()):
        chunks.append({
            "text": f"Company: {company}\nRole: {title}\nLocation: {location}\n{c}",
            "source": company,
            "section": "overview",
            "job_id": job["job_id"]
        })

    # Responsibilities chunk
    if "Role Description" in description:
        responsibilities = description.split("Role Description")[1].split("Qualifications")[0] \
            if "Qualifications" in description else description.split("Role Description")[1]
        for c in split_text(responsibilities.strip()):
            chunks.append({
                "text": f"Company: {company}\nRole: {title}\nResponsibilities:\n{c}",
                "source": company,
                "section": "responsibilities",
                "job_id": job["job_id"]
            })

    # Qualifications chunk
    if "Qualifications" in description:
        qualifications = description.split("Qualifications")[1]
        for c in split_text(qualifications.strip()):
            chunks.append({
                "text": f"Company: {company}\nRole: {title}\nQualifications:\n{c}",
                "source": company,
                "section": "qualifications",
                "job_id": job["job_id"]
            })

    return chunks

def ingest_jobs_to_qdrant(keyword: str, location: str = "Malaysia", per_page: int = 10):
    # 1️⃣ Search jobs via API
    jobs = search_jobs(keyword, location, per_page=per_page)

    all_chunks = []
    for job in jobs:
        job_chunks = chunk_job(job)
        all_chunks.extend(job_chunks)

    if not all_chunks:
        print("No jobs found to ingest.")
        return

    # 2️⃣ Embed all chunks
    texts = [c["text"] for c in all_chunks]
    vectors = embed_texts(texts)

    # 3️⃣ Generate deterministic UUIDs based on job_id + chunk index
    ids = [str(uuid.uuid5(uuid.NAMESPACE_URL, f"{c['job_id']}:{i}")) for i, c in enumerate(all_chunks)]

    # 4️⃣ Upsert into Qdrant
    storage = QdrantStorage()
    storage.upsert(ids, vectors, all_chunks)

    print(f"Ingested {len(all_chunks)} chunks into Qdrant.")