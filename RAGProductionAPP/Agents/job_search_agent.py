from dotenv import load_dotenv
from LLM.llm import llm
from tools.job_cleanning_chunk import ingest_jobs_to_qdrant
from client import inngest_client
from tools.job_searcher import search_jobs
from langchain_core.prompts import ChatPromptTemplate
import inngest
import json

load_dotenv()


@inngest_client.create_function(
    fn_id="RAG: Job Search Agent",
    trigger=inngest.TriggerEvent(event="rag/job_search_agent")
)
async def rag_job_search_agent(ctx: inngest.Context):
    keyword = ctx.event.data.get("keyword", "")
    location = ctx.event.data.get("location", "Malaysia")
    per_page = int(ctx.event.data.get("per_page", 5))

    jobs = search_jobs(keyword, location, per_page=per_page)

    ingest_jobs_to_qdrant(keyword, location, per_page=per_page)
    # Optional: format nicely for frontend
    results = [
    {
        "title": job.get("job_title", ""),
        "company": job.get("employer_name", ""),
        "job_description": job.get("job_description", ""),
        "job_requirement": job.get("job_requirements", ""),
        "link": job.get("job_apply_link", "")
    }
    for job in jobs
    ]


    prompt = ChatPromptTemplate.from_template("""
    You are a Senior HR Specialist.

    From the job list below, generate structured job summaries.

    Job List:
    {results}

    Return ONLY valid JSON in the following format:

    {{
    "jobs": [
        {{
        "title": "",
        "company": "",
        "required_skills": [],
        "preferred_skills": [],
        "education": [],
        "experience_required": "",
        "link": "",
        "role_summary": ""
        }}
    ]
    }}

    Rules:
    - Do NOT include explanations
    - Do NOT include markdown
    - Output MUST be valid JSON
    """)

    chain = prompt | llm



    results_json = json.dumps(results, indent=2)

    response = await chain.ainvoke({"results": results_json})

    # Fix escaped newlines
    answer = response.content.replace("\\n", "\n").strip()

    
    return answer
