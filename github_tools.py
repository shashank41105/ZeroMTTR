import os
from dotenv import load_dotenv
from github import Github

load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GITHUB_REPO = os.getenv("GITHUB_REPO", "shashank41105/ZeroMTTR")

def log_to_file(msg: str):
    try:
        with open("gateway.log", "a", encoding="utf-8") as f:
            f.write(f"[GitHub Tools] {msg}\n")
    except Exception:
        pass

def create_post_mortem_file(filename: str, content: str) -> str:
    """Commits a post-mortem Markdown file to the configured GitHub repo, falling back to local file write."""
    
    # 1. Fallback: Local write if credentials are not configured
    if not GITHUB_TOKEN or GITHUB_TOKEN == "your-github-token":
        log_to_file("GITHUB_TOKEN is missing or placeholder. Saving post-mortem locally...")
        return save_local_post_mortem(filename, content)
        
    log_to_file(f"Attempting to push '{filename}' to GitHub repo '{GITHUB_REPO}'...")
    try:
        g = Github(GITHUB_TOKEN)
        repo = g.get_repo(GITHUB_REPO)
        
        # Define directory path inside repo
        path = f"post-mortems/{filename}"
        commit_message = f"docs: add SRE incident post-mortem for {filename}"
        
        # Check if file already exists to update it, or create a new one
        try:
            contents = repo.get_contents(path)
            # File exists -> update
            repo.update_file(
                path=path,
                message=commit_message,
                content=content,
                sha=contents.sha
            )
            log_to_file(f"Successfully updated post-mortem on GitHub: {path}")
            return f"github:{GITHUB_REPO}/{path}"
        except Exception:
            # File doesn't exist -> create
            repo.create_file(
                path=path,
                message=commit_message,
                content=content
            )
            log_to_file(f"Successfully created post-mortem on GitHub: {path}")
            return f"github:{GITHUB_REPO}/{path}"
            
    except Exception as e:
        log_to_file(f"[ERROR] GitHub upload failed: {e}. Falling back to local save...")
        return save_local_post_mortem(filename, content)

def save_local_post_mortem(filename: str, content: str) -> str:
    """Saves post-mortem report locally in post_mortems/ directory."""
    local_dir = "post_mortems"
    if not os.path.exists(local_dir):
        os.makedirs(local_dir)
        
    filepath = os.path.join(local_dir, filename)
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        log_to_file(f"Saved post-mortem locally at: {filepath}")
        return f"local:{filepath}"
    except Exception as e:
        log_to_file(f"[CRITICAL ERROR] Failed to save post-mortem locally: {e}")
        return f"failed: {e}"
