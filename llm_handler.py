import os
import sys
from dotenv import load_dotenv

# Import provider SDKs and catch import errors if any are missing
try:
    from groq import Groq
    import groq
except ImportError:
    Groq = None

try:
    import google.generativeai as genai
    from google.api_core.exceptions import GoogleAPICallError
except ImportError:
    genai = None

try:
    from openai import OpenAI
    import openai
except ImportError:
    OpenAI = None

# Load environment variables
load_dotenv()

class LLMHandler:
    def __init__(self):
        # Configure fallback order
        order_str = os.getenv("LLM_FALLBACK_ORDER", "groq,gemini,openai")
        self.fallback_order = [p.strip().lower() for p in order_str.split(",") if p.strip()]
        
        # Load API keys
        self.groq_key = os.getenv("GROQ_API_KEY")
        self.gemini_key = os.getenv("GEMINI_API_KEY")
        self.openai_key = os.getenv("OPENAI_API_KEY")

        # Models
        self.groq_model = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
        self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
        self.openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

        # Clients
        self.clients = {}
        self._init_clients()

    def _init_clients(self):
        # Groq Initialization
        if self.groq_key and Groq:
            try:
                self.clients["groq"] = Groq(api_key=self.groq_key)
                print("[LLMHandler] Initialized Groq client.")
            except Exception as e:
                print(f"[LLMHandler] Failed to initialize Groq client: {e}")
        elif not Groq:
            print("[LLMHandler] Groq package is not installed.")

        # Gemini Initialization
        if self.gemini_key and genai:
            try:
                genai.configure(api_key=self.gemini_key)
                self.clients["gemini"] = True # Flag showing it's configured
                print("[LLMHandler] Initialized Gemini client.")
            except Exception as e:
                print(f"[LLMHandler] Failed to initialize Gemini client: {e}")
        elif not genai:
            print("[LLMHandler] google-generativeai package is not installed.")

        # OpenAI Initialization
        if self.openai_key and OpenAI:
            try:
                self.clients["openai"] = OpenAI(api_key=self.openai_key)
                print("[LLMHandler] Initialized OpenAI client.")
            except Exception as e:
                print(f"[LLMHandler] Failed to initialize OpenAI client: {e}")
        elif not OpenAI:
            print("[LLMHandler] OpenAI package is not installed.")

    def ask(self, prompt: str) -> str:
        """Sends prompt to the prioritized list of LLM providers until one succeeds."""
        attempted = []
        for provider in self.fallback_order:
            if provider not in self.clients:
                # Skip if client is not configured
                continue

            attempted.append(provider)
            try:
                if provider == "groq":
                    print(f" -> Querying Groq ({self.groq_model})...")
                    client = self.clients["groq"]
                    response = client.chat.completions.create(
                        model=self.groq_model,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.0
                    )
                    return response.choices[0].message.content

                elif provider == "gemini":
                    print(f" -> Querying Gemini ({self.gemini_model})...")
                    model = genai.GenerativeModel(self.gemini_model)
                    response = model.generate_content(
                        prompt,
                        generation_config=genai.types.GenerationConfig(temperature=0.0)
                    )
                    return response.text

                elif provider == "openai":
                    print(f" -> Querying OpenAI ({self.openai_model})...")
                    client = self.clients["openai"]
                    response = client.chat.completions.create(
                        model=self.openai_model,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.0
                    )
                    return response.choices[0].message.content

            except Exception as e:
                print(f"⚠️ [LLMHandler] Provider '{provider}' failed: {e}")
                print("Falling back to the next provider...")

        # If we reached here, all configured clients failed or none were configured
        available_keys = []
        if self.groq_key: available_keys.append("GROQ")
        if self.gemini_key: available_keys.append("GEMINI")
        if self.openai_key: available_keys.append("OPENAI")
        
        raise RuntimeError(
            f"All attempted LLM providers failed or none are configured. "
            f"Attempted list: {attempted}. "
            f"Available keys in env: {available_keys}. "
            f"Fallback order list: {self.fallback_order}."
        )

if __name__ == "__main__":
    # Self-test code
    print("Testing LLMHandler...")
    try:
        handler = LLMHandler()
        res = handler.ask("Say 'Hello' in 1 word.")
        print(f"Test Response: {res.strip()}")
    except Exception as e:
        print(f"Self-test failed: {e}")
