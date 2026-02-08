import logging
from fastapi import FastAPI
import inngest
import inngest.fast_api
from dotenv import load_dotenv
from qdrant_client import QdrantClient
import uuid
import os
# import datatime
from inngest.experimental import ai
from tools.data_loader import load_and_chunk_pdf, embed_texts
from tools.pdf_ingester import rag_ingest_pdf
from Agents.query_agent import rag_query_pdf_agent
from qdrant_storage.vector_db import QdrantStorage
from custom.custom_types import RAGChunkAndSrc, RAGUpsertResult, RAGSearchResult, RAGQueryRequest
from Agents.job_search_agent import rag_job_search_agent
from client import inngest_client



app = FastAPI()


inngest.fast_api.serve(app, inngest_client,[rag_ingest_pdf, rag_query_pdf_agent, rag_job_search_agent])