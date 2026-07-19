import sys
import io
from llm_handler import LLMHandler
from commander import IncidentCommander

# Reconfigure stdout/stderr to support UTF-8 on Windows consoles
if sys.platform.startswith('win'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

def main():
    print("Initializing Multi-Agent Incident Resolution Pipeline...")
    try:
        # Initialize the fallback-capable LLM handler
        llm_handler = LLMHandler()
        
        # Initialize commander
        commander = IncidentCommander(llm_client=llm_handler)
        
        # Test Case: Database Connection Timeout
        incident_report = "Our frontend is showing 504 Gateway Timeouts and users are getting database connection errors."
        
        print("\nRunning test workflow...")
        final_report = commander.run_workflow(incident_report)
        
        print("--- FINAL COMMS REPORT ---")
        print(final_report)
        print("--------------------------")
        
    except Exception as e:
        print(f"\n[ERROR] Pipeline run failed: {e}")

if __name__ == "__main__":
    main()
