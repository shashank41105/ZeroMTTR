import os
import sys
from dotenv import load_dotenv
from supabase import create_client, Client
from sentence_transformers import SentenceTransformer

# Load environment variables
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    print("[ERROR] Credentials missing from .env")
    sys.exit(1)

# Initialize embedding model
print("Loading sentence-transformers model...")
model = SentenceTransformer('all-MiniLM-L6-v2')

# Create Supabase client
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def test_search(query_text):
    print(f"\n--- Testing Search for: '{query_text}' ---")
    
    # Generate query embedding
    query_embedding = model.encode(query_text).tolist()
    
    # Query matching function in Supabase via RPC
    try:
        response = supabase.rpc(
            "match_runbooks",
            {
                "query_embedding": query_embedding,
                "match_threshold": 0.3,
                "match_count": 2
            }
        ).execute()
        
        results = response.data
        if not results:
            print("No matches found.")
            return
            
        print(f"Found {len(results)} matches:")
        for idx, match in enumerate(results, 1):
            print(f"\n[{idx}] Similarity: {match['similarity']:.4f}")
            print(f"Source file: {match['metadata'].get('source')}")
            print("Content Snippet:")
            # Print first 3 lines of the matched content
            lines = match['content'].split('\n')
            for line in lines[:4]:
                print(f"  {line}")
    except Exception as e:
        print(f"[ERROR] Search RPC failed: {e}")

if __name__ == "__main__":
    test_search("access denied on s3 bucket prod-assets-main")
    test_search("database connection pooling timeout error")
    test_search("emergency response procedures when systems break without panic")
    test_search("how to write a blameless postmortem and learn from failure")
