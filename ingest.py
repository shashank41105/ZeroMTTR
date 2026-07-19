import os
import sys
from dotenv import load_dotenv
from supabase import create_client, Client
from sentence_transformers import SentenceTransformer

# Load environment variables from .env file
load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
KNOWLEDGE_BASE_PATH = "./knowledge_base"

if not SUPABASE_URL or not SUPABASE_KEY:
    print("[ERROR] SUPABASE_URL and SUPABASE_KEY must be set in your .env file.")
    print("Please copy .env.template to .env and fill in your Supabase credentials.")
    sys.exit(1)

# Initialize embedding model (Free, runs locally on your CPU/GPU)
print("Loading sentence-transformers model (all-MiniLM-L6-v2)...")
model = SentenceTransformer('all-MiniLM-L6-v2') 
print("Model loaded successfully.")

# Create Supabase client
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def ingest_docs():
    if not os.path.exists(KNOWLEDGE_BASE_PATH):
        print(f"[ERROR] Knowledge base directory '{KNOWLEDGE_BASE_PATH}' does not exist.")
        return

    files = [f for f in os.listdir(KNOWLEDGE_BASE_PATH) if f.endswith(".md")]
    if not files:
        print(f"[WARNING] No markdown files found in {KNOWLEDGE_BASE_PATH}")
        return

    print(f"Found {len(files)} files to ingest.")

    for filename in files:
        file_path = os.path.join(KNOWLEDGE_BASE_PATH, filename)
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
                
                # Generate vector embedding (384 dimensions)
                print(f"Vectorizing {filename}...")
                embedding = model.encode(text).tolist()
                
                # Save to Supabase
                data = {
                    "content": text,
                    "embedding": embedding,
                    "metadata": {"source": filename}
                }
                
                print(f"Inserting {filename} into Supabase...")
                supabase.table("runbooks").insert(data).execute()
                print(f"[SUCCESS] Ingested {filename}")
        except Exception as e:
            print(f"[ERROR] Failed to ingest {filename}: {e}")

if __name__ == "__main__":
    ingest_docs()
