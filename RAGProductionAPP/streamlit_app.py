import asyncio
from pathlib import Path
import time
import json
import streamlit as st
import inngest
from dotenv import load_dotenv
import os
import requests

load_dotenv()

st.set_page_config(page_title="RAG PDF & Job Agent", page_icon="📄", layout="centered")

# ----------------- Inngest Client -----------------
@st.cache_resource
def get_inngest_client() -> inngest.Inngest:
    return inngest.Inngest(app_id="rag_app", is_production=False)

# ----------------- PDF Upload & RAG -----------------
def save_uploaded_pdf(file) -> Path:
    uploads_dir = Path("uploads")
    uploads_dir.mkdir(parents=True, exist_ok=True)
    file_path = uploads_dir / file.name
    file_bytes = file.getbuffer()
    file_path.write_bytes(file_bytes)
    return file_path

async def send_rag_ingest_event(pdf_path: Path) -> None:
    client = get_inngest_client()
    await client.send(
        inngest.Event(
            name="rag/ingest_pdf",
            data={
                "pdf_path": str(pdf_path.resolve()),
                "source_id": pdf_path.name,
            },
        )
    )

st.title("Upload a PDF to Ingest")
uploaded = st.file_uploader("Choose a PDF", type=["pdf"], accept_multiple_files=False)

if uploaded is not None:
    with st.spinner("Uploading and triggering ingestion..."):
        path = save_uploaded_pdf(uploaded)
        asyncio.run(send_rag_ingest_event(path))
        time.sleep(0.3)
    st.success(f"Triggered ingestion for: {path.name}")
    st.caption("You can upload another PDF if you like.")

st.divider()
st.title("Ask a question about your PDFs")

async def send_rag_query_event(question: str, top_k: int) -> str:
    client = get_inngest_client()
    result = await client.send(
        inngest.Event(
            name="rag/query_pdf_ai",
            data={
                "question": question,
                "top_k": top_k,
            },
        )
    )
    return result[0]

def _inngest_api_base() -> str:
    return os.getenv("INNGEST_API_BASE", "http://127.0.0.1:8288/v1")

def fetch_runs(event_id: str) -> list[dict]:
    url = f"{_inngest_api_base()}/events/{event_id}/runs"
    resp = requests.get(url)
    resp.raise_for_status()
    data = resp.json()
    return data.get("data", [])

def wait_for_run_output(event_id: str, timeout_s: float = 120.0, poll_interval_s: float = 0.5) -> dict:
    start = time.time()
    last_status = None
    while True:
        runs = fetch_runs(event_id)
        if runs:
            run = runs[0]
            status = run.get("status")
            last_status = status or last_status
            if status in ("Completed", "Succeeded", "Success", "Finished"):
                return run.get("output") or {}
            if status in ("Failed", "Cancelled"):
                raise RuntimeError(f"Function run {status}")
        if time.time() - start > timeout_s:
            raise TimeoutError(f"Timed out waiting for run output (last status: {last_status})")
        time.sleep(poll_interval_s)

with st.form("rag_query_form"):
    question = st.text_input("Your question")
    top_k = st.number_input("How many chunks to retrieve", min_value=1, max_value=20, value=5, step=1)
    submitted = st.form_submit_button("Ask")

    if submitted and question.strip():
        with st.spinner("Sending event and generating answer..."):
            event_id = asyncio.run(send_rag_query_event(question.strip(), int(top_k)))
            output = wait_for_run_output(event_id)
            answer = output.get("answer", "")
            sources = output.get("sources", [])

        st.subheader("Answer")
        st.write(answer or "(No answer)")
        if sources:
            st.caption("Sources")
            for s in sources:
                st.write(f"- {s}")

# ----------------- Job Search Agent -----------------
st.divider()
st.title("Job Search Agent")

async def send_job_search_event(keyword: str, location: str = "Malaysia", per_page: int = 5) -> str:
    client = get_inngest_client()
    result = await client.send(
        inngest.Event(
            name="rag/job_search_agent",
            data={
                "keyword": keyword,
                "location": location,
                "per_page": per_page
            }
        )
    )
    return result[0]

with st.form("job_search_form"):
    job_keyword = st.text_input("Job title or keyword", value="AI Engineer")
    job_location = st.text_input("Location", value="Malaysia")
    per_page = st.number_input("Number of results", min_value=1, max_value=10, value=5, step=1)
    submitted_jobs = st.form_submit_button("Search Jobs")

    if submitted_jobs and job_keyword.strip():
        with st.spinner("Searching for jobs..."):
            event_id = asyncio.run(send_job_search_event(job_keyword.strip(), job_location.strip(), int(per_page)))
            output = wait_for_run_output(event_id)

            # Parse output if it's a string
            if isinstance(output, str):
                try:
                    output_dict = json.loads(output)
                except json.JSONDecodeError:
                    st.error("Failed to parse job agent output. Raw output:")
                    st.write(output)
                    output_dict = {}
            else:
                output_dict = output

            job_results = output_dict.get("jobs", [])

        st.subheader("Job Results")
        if job_results:
            for job in job_results:
                st.markdown(f"**{job.get('title','')}** at *{job.get('company','')}*")
                st.markdown(f"Required Skills: {', '.join(job.get('required_skills', []))}")
                st.markdown(f"Preferred Skills: {', '.join(job.get('preferred_skills', []))}")
                st.markdown(f"Experience Required: {job.get('experience_required','')}")
                st.markdown(f"Education: {', '.join(job.get('education', []))}")
                st.markdown(f"Role Summary: {job.get('role_summary','')}")
                st.markdown(f"[Apply here]({job.get('link','')})")
                st.write("---")
        else:
            st.write("No jobs found.")