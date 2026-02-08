import uuid
import requests 
import os 
import inngest
from dotenv import load_dotenv
import http.client
import urllib.parse
import json
from pprint import pprint

load_dotenv()


def search_jobs(keyword: str, location: str = "Malaysia", page: int = 1, per_page: int = 5):
    API_KEY = os.getenv("JOB_SEARCH_API_KEY")  # store your API key in .env
    conn = http.client.HTTPSConnection("api.openwebninja.com")

    query_params = urllib.parse.urlencode({
        "query": keyword,
        "location": location,
        "country": "MY",
        "page": str(page),
        "job_provider": "linkedin",
        "per_page": str(per_page)
    })

    headers = {
        "x-api-key": API_KEY
    }

    conn.request("GET", f"/jsearch/search?{query_params}", headers=headers)
    res = conn.getresponse()
    data = res.read()
    jobs_json = json.loads(data.decode("utf-8"))

    # return only the first `per_page` jobs
    jobs = jobs_json.get("data", [])[:per_page]


    return jobs


