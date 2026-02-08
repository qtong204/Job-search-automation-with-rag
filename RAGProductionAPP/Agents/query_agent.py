from client import inngest_client
import inngest
from tools.data_loader import embed_texts, load_and_chunk_pdf
from qdrant_storage.vector_db import QdrantStorage
from custom.custom_types import RAGSearchResult
from inngest.experimental import ai
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import os
from LLM.llm import llm
from dotenv import load_dotenv

load_dotenv()

@inngest_client.create_function(
    fn_id="RAG: Query PDF",
    trigger=inngest.TriggerEvent(event="rag/query_pdf_ai")
)
async def rag_query_pdf_agent(ctx: inngest.Context):
    def _search(question: str, top_k: int = 5) -> RAGSearchResult:
        query_vec = embed_texts([question])[0]
        store = QdrantStorage()
        found = store.search(query_vec, top_k)

        return RAGSearchResult(contexts=found["contexts"], sources=found["sources"])
    
    question = ctx.event.data["question"]
    top_k = int(ctx.event.data.get("top_k", 5))
    
    found = await ctx.step.run("embed-and-search", lambda: _search(question, top_k), output_type=RAGSearchResult)

    context_block = "\n\n".join(f"- {c}" for c in found.contexts)
    prompt = ChatPromptTemplate.from_template("""
    You are a Senior HR Specialist.

    Use ONLY the provided context to answer the question.

    Context:
    {context}

    Question:
    {question}

    Provide a clear and concise answer.
    """)

    chain = prompt | llm

    response = await chain.ainvoke({
        "context": context_block,
        "question": question
    })

    answer = response.content.strip()

    return {
        "answer": answer,
        "sources": found.sources,
        "num_contexts": len(found.contexts)
    }