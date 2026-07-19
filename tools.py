import os
from dotenv import load_dotenv
from supabase import create_client, Client
from sentence_transformers import SentenceTransformer

# Load environment variables from .env
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in your .env file.")

# Initialize embedding model (Free, runs locally on your CPU/GPU)
model = SentenceTransformer('all-MiniLM-L6-v2') 
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def fetch_mock_logs(error_type: str):
    """Simulates pulling logs from a system. In real life, this would be an API call to Datadog/Splunk."""
    mock_logs = {
        "db": "ERROR: connection limit exceeded for user 'admin'. 100/100 connections used. Timestamp: 2026-07-15 21:00:00",
        "redis": "WARNING: Evicting 500 keys due to maxmemory-policy. Memory usage at 98%.",
        "s3": "403 Forbidden: User is not authorized to perform: s3:PutObject on bucket 'prod-assets-main'."
    }
    cleaned_type = error_type.lower().strip()
    return mock_logs.get(cleaned_type, f"Log search returned no results for '{cleaned_type}'. General system instability detected.")

def search_runbooks(query: str):
    """Queries the Supabase vector store for the most relevant runbook."""
    # 1. Embed the query
    query_embedding = model.encode(query).tolist()
    
    # 2. Call the RPC function
    response = supabase.rpc("match_runbooks", {
        "query_embedding": query_embedding,
        "match_threshold": 0.3,
        "match_count": 2
    }).execute()
    
    results = response.data
    if not results:
        return "No matching runbooks found in the knowledge base."
    
    # Combine the content of the top matches
    context = "\n---\n".join([r['content'] for r in results])
    return context
