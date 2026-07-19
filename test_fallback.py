import sys
import io
from llm_handler import LLMHandler

# Support UTF-8 on Windows
if sys.platform.startswith('win'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

def main():
    print("Initializing LLMHandler for fallback test...")
    handler = LLMHandler()
    
    # Intentionally corrupt the Groq model name to trigger a failure
    print("\n[Test] Setting Groq model to 'invalid-model' to force failure...")
    handler.groq_model = "invalid-model"
    
    print("Sending request to LLMHandler...")
    try:
        response = handler.ask("Respond with exactly one word: 'Success'")
        print("\n[Result] Response received:")
        print(response.strip())
        print("\n✅ Fallback logic successfully routed the query to the next provider!")
    except Exception as e:
        print(f"\n❌ Fallback test failed: {e}")

if __name__ == "__main__":
    main()
