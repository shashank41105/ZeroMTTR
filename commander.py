from tools import fetch_mock_logs, search_runbooks
from llm_handler import LLMHandler

class IncidentCommander:
    def __init__(self, llm_client: LLMHandler):
        self.llm = llm_client

    def propose_resolution(self, user_input: str) -> dict:
        """Agent 1 & 2: Triages component, retrieves logs, matches runbook, and proposes technical resolution."""
        print("\n==========================================")
        print("[Triage Investigator] Agent 1 starting...")
        print(f"Incident Report: '{user_input}'")
        
        # Step 1: Triage
        triage_prompt = (
            f"Based on the following incident report, identify which system component is failing: "
            f"either 'db', 'redis', or 's3'. Output ONLY the word 'db', 'redis', or 's3' and nothing else.\n\n"
            f"Incident Report: {user_input}"
        )
        component = self.llm.ask(triage_prompt).strip().lower()
        print(f"Triage Result: Component identified as '{component}'")
        
        # Fetch logs for the identified component
        logs = fetch_mock_logs(component)
        print(f"Retrieved logs for component '{component}':\n  {logs}")
        
        print("\n[Runbook Resolver] Agent 2 searching...")
        # Step 2: Resolution Search & Proposing Solution
        print("Searching SRE Knowledge Base vector database...")
        runbook_context = search_runbooks(logs)
        print("Found relevant runbooks in vector database. Proposing resolution...")
        
        resolver_prompt = (
            f"You are the Runbook Resolver (Agent 2), an expert SRE. "
            f"Based on the following system logs and the matched runbook context, provide a detailed step-by-step technical fix.\n\n"
            f"System Logs:\n{logs}\n\n"
            f"Matched Runbooks:\n{runbook_context}\n\n"
            f"Technical Resolution Steps:"
        )
        resolution = self.llm.ask(resolver_prompt)
        print("Resolution plan proposed successfully.")
        print("==========================================\n")
        
        return {
            "component": component,
            "logs": logs,
            "resolution": resolution
        }

    def finalize_comms(self, resolution: str) -> str:
        """Agent 3: Formats the proposed technical resolution into Dev and Executive reports."""
        print("\n==========================================")
        print("[Communications Officer] Agent 3 formatting...")
        
        comms_prompt = (
            f"You are the Communications Officer (Agent 3). Based on the technical resolution plan below, "
            f"generate two distinct status updates:\n"
            f"1. **Devs / Engineering Update**: Technical summary, listing specific steps and warnings.\n"
            f"2. **Management / Executive Update**: Business impact, status, and high-level non-technical summary.\n\n"
            f"Technical Resolution Plan:\n{resolution}\n\n"
            f"Formatted Comms Report:"
        )
        final_report = self.llm.ask(comms_prompt)
        print("Formatted reports generated.")
        print("==========================================\n")
        
        return final_report

    def generate_post_mortem(self, logs: str, resolution: str, comms_report: str) -> str:
        """Agent 4: Compiles a detailed SRE Incident Post-Mortem Report based on logs, resolution, and comms."""
        print("\n==========================================")
        print("[Historian] Agent 4 compiling post-mortem...")
        
        prompt = (
            f"You are the Historian (Agent 4), an expert SRE. Your job is to write a comprehensive "
            f"and professional Incident Post-Mortem Report in Markdown format based on the following details.\n\n"
            f"System Logs:\n{logs}\n\n"
            f"Technical Resolution Plan:\n{resolution}\n\n"
            f"Communications Status Reports:\n{comms_report}\n\n"
            f"Please draft the report using the following structure:\n"
            f"# Incident Post-Mortem: [Brief Title]\n"
            f"**Date:** [Date of Incident]\n"
            f"**Severity:** [High/Medium/Low]\n"
            f"**Owner:** [SRE Team]\n\n"
            f"## 1. Executive Summary\n"
            f"[High-level description of what happened, business impact, and resolution]\n\n"
            f"## 2. Timeline\n"
            f"[Bullet-point chronological timeline of events (Triage, Analysis, Resolution)]\n\n"
            f"## 3. Root Cause Analysis\n"
            f"[Detailed technical explanation of what caused the issue, including logs]\n\n"
            f"## 4. Resolution Steps\n"
            f"[Step-by-step documentation of the actions taken to fix the issue]\n\n"
            f"## 5. Preventative Actions\n"
            f"[Specific technical steps or monitoring changes to prevent this from happening again]\n\n"
            f"Markdown Post-Mortem Report:"
        )
        post_mortem = self.llm.ask(prompt)
        print("Post-mortem report compiled successfully.")
        print("==========================================\n")
        return post_mortem

    def run_workflow(self, user_input: str) -> str:
        """Runs the entire pipeline end-to-end: proposes resolution, finalizes comms, and generates post-mortem."""
        result = self.propose_resolution(user_input)
        comms_report = self.finalize_comms(result["resolution"])
        # We also generate the post-mortem as part of the workflow
        self.generate_post_mortem(result["logs"], result["resolution"], comms_report)
        return comms_report

