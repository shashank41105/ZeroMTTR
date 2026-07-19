import os
import sys
import io
import json
from dotenv import load_dotenv
from fastapi import FastAPI, Request, BackgroundTasks
from slack_sdk import WebClient
from commander import IncidentCommander
from llm_handler import LLMHandler
import github_tools

# Reconfigure stdout/stderr to support UTF-8 on Windows consoles
if sys.platform.startswith('win'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Load environment variables
load_dotenv()

SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN")

app = FastAPI(title="SRE Incident Commander Slack Gateway")

# Setup local file logging to bypass stdout buffering
LOG_FILE = "gateway.log"

def log_message(msg: str):
    full_msg = f"[Gateway] {msg}"
    print(full_msg, flush=True)
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(full_msg + "\n")
    except Exception as e:
        print(f"Failed to write to log file: {e}", flush=True)

# In-memory storage for incident states keyed by thread_ts
INCIDENT_STATE = {}

# Initialize LLM handler and commander
log_message("Initializing LLM handler and commander...")
llm_handler = LLMHandler()
commander = IncidentCommander(llm_client=llm_handler)

# Initialize Slack Client (if token is available)
slack_client = None
if SLACK_BOT_TOKEN:
    slack_client = WebClient(token=SLACK_BOT_TOKEN)
    log_message("Slack client initialized.")
else:
    log_message("[WARNING] SLACK_BOT_TOKEN is not set in your .env file. Slack features will fail.")

async def process_incident_proposal(channel_id: str, user_text: str):
    """The Worker - Step 1: Triages incident, fetches logs, finds runbook, and proposes fix with interactive buttons."""
    if not slack_client:
        log_message("[ERROR] Background task run failed: Slack client is not initialized.")
        return

    thread_ts = None
    try:
        # 1. Post triage acknowledgement message immediately
        log_message("Sending triage acknowledgement message to Slack...")
        ack_res = slack_client.chat_postMessage(
            channel=channel_id,
            text="[Incident Commander] Triage investigator activated. Analyzing logs, please stand by..."
        )
        
        # Capture the message timestamp to use as the thread parent ID
        thread_ts = ack_res.get("ts")
        log_message(f"Acknowledgement sent. Thread timestamp: {thread_ts}")
        
        # 2. Run Stage 1 of the IncidentCommander workflow
        log_message("Invoking IncidentCommander propose_resolution...")
        result = commander.propose_resolution(user_text)
        log_message("propose_resolution completed successfully.")
        
        # 3. Store the state of this incident
        INCIDENT_STATE[thread_ts] = {
            "channel_id": channel_id,
            "logs": result["logs"],
            "component": result["component"],
            "resolution": result["resolution"],
            "user_text": user_text
        }
        log_message(f"Incident state stored for thread '{thread_ts}'.")
        
        # Ensure proposal resolution fits within Slack's 3000 character block limit
        display_resolution = result['resolution']
        if len(display_resolution) > 2000:
            display_resolution = display_resolution[:2000] + "\n\n... *(proposal truncated due to Slack character limit)*"
        
        # 4. Construct Slack Block Kit blocks with Approve/Deny buttons
        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f"📚 *Proposed Resolution for component `{result['component'].upper()}`:*\n\n"
                        f"{display_resolution}"
                    )
                }
            },
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "Approve Fix ✔️"},
                        "style": "primary",
                        "action_id": "approve_fix",
                        "value": thread_ts
                    },
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "Deny Fix ❌"},
                        "style": "danger",
                        "action_id": "deny_fix",
                        "value": thread_ts
                    }
                ]
            }
        ]
        
        # 5. Post the proposal with interactive buttons in the thread
        slack_client.chat_postMessage(
            channel=channel_id,
            thread_ts=thread_ts,
            blocks=blocks,
            text=f"Proposed Resolution for {result['component'].upper()}"
        )
        log_message(f"[SUCCESS] Proposal posted with interactive buttons (Thread: {thread_ts})")
        
    except Exception as e:
        log_message(f"[ERROR] Background proposal task failed: {e}")
        if thread_ts:
            try:
                slack_client.chat_postMessage(
                    channel=channel_id,
                    thread_ts=thread_ts,
                    text=f"[Incident Commander] Error: Failed to generate proposal: {e}"
                )
            except Exception as se:
                log_message(f"Failed to post proposal error to Slack: {se}")

async def process_comms_finalization(channel_id: str, thread_ts: str, logs: str, resolution: str):
    """The Worker - Step 2: Runs the Communications Officer (Agent 3), posts final report, generates post-mortem, and commits it."""
    try:
        log_message(f"Starting background finalization for thread '{thread_ts}'...")
        
        # Run Agent 3 (Comms)
        report = commander.finalize_comms(resolution)
        
        # Post the final report to the Slack thread
        slack_client.chat_postMessage(
            channel=channel_id,
            thread_ts=thread_ts,
            text=report
        )
        log_message(f"[SUCCESS] Final comms reports posted in thread '{thread_ts}'")
        
        # Run Agent 4 (The Historian): Generate Incident Post-Mortem
        log_message("Invoking IncidentCommander generate_post_mortem...")
        post_mortem = commander.generate_post_mortem(logs, resolution, report)
        log_message("generate_post_mortem completed successfully.")
        
        # Save post-mortem to GitHub (falls back to local save if credentials fail)
        filename = f"incident_{thread_ts.replace('.', '_')}.md"
        save_location = github_tools.create_post_mortem_file(filename, post_mortem)
        
        # Notify Slack channel of the post-mortem
        if save_location.startswith("github:"):
            repo_path = save_location.split("github:")[1]
            post_mortem_url = f"https://github.com/{repo_path}"
            slack_message = f"📝 *Post-Mortem Compiled:* Committed to GitHub at <{post_mortem_url}|{repo_path}>"
        else:
            local_path = save_location.split("local:")[1]
            slack_message = f"📝 *Post-Mortem Compiled:* Saved locally at `{local_path}` (GitHub upload skipped/failed)."
            
        slack_client.chat_postMessage(
            channel=channel_id,
            thread_ts=thread_ts,
            text=slack_message
        )
        log_message(f"Post-mortem status notification sent to Slack. Location: {save_location}")
        
        # Cleanup state store
        INCIDENT_STATE.pop(thread_ts, None)
        
    except Exception as e:
        log_message(f"[ERROR] Finalizing comms or post-mortem failed: {e}")
        try:
            slack_client.chat_postMessage(
                channel=channel_id,
                thread_ts=thread_ts,
                text=f"[Incident Commander] Error generating final reports or post-mortem: {e}"
            )
        except Exception as se:
            log_message(f"Failed to post interactive error to Slack: {se}")

@app.post("/slack/events")
async def slack_events(request: Request, background_tasks: BackgroundTasks):
    content_type = request.headers.get("content-type", "")
    
    if "application/x-www-form-urlencoded" in content_type:
        data = dict(await request.form())
    else:
        try:
            data = await request.json()
        except Exception:
            data = {}

    # 1. Handle Slack URL Verification challenge
    if data.get("type") == "url_verification":
        log_message("Received Slack URL verification challenge.")
        return {"challenge": data.get("challenge")}

    # 2. Handle Slash Command (e.g. /incident-alert)
    if "command" in data:
        command = data.get("command")
        channel_id = data.get("channel_id")
        user_text = data.get("text", "").strip()
        user_name = data.get("user_name", "Unknown User")
        
        log_message(f"Received slash command '{command}' from user '{user_name}' in channel '{channel_id}'")
        log_message(f"Alert text: '{user_text}'")

        if not user_text:
            return {
                "response_type": "ephemeral",
                "text": "Please provide incident details. Usage: `/incident-alert <details>`"
            }

        # Queue the proposal task
        background_tasks.add_task(process_incident_proposal, channel_id, user_text)
        log_message("Background task process_incident_proposal queued.")

        # Immediate response to Slack to satisfy 3s timeout
        return {
            "response_type": "ephemeral",
            "text": "Incident triage initiated. Accessing logs and checking knowledge base... 🕵️"
        }

    return {"status": "ok"}

@app.post("/slack/interactive")
async def slack_interactive(request: Request, background_tasks: BackgroundTasks):
    """Processes interactive component actions (Approve/Deny buttons) from Slack."""
    form_data = await request.form()
    payload_str = form_data.get("payload")
    if not payload_str:
        log_message("[ERROR] Interactive request missing payload field.")
        return {"status": "error", "message": "No payload found"}
    
    try:
        payload = json.loads(payload_str)
    except Exception as e:
        log_message(f"[ERROR] Failed to parse interactive payload JSON: {e}")
        return {"status": "error", "message": "Invalid JSON payload"}
    
    actions = payload.get("actions", [])
    if not actions:
        return {"status": "ok"}
        
    action = actions[0]
    action_id = action.get("action_id")
    thread_ts = action.get("value") # thread_ts was embedded in the button value
    message_ts = payload.get("message", {}).get("ts")
    channel_id = payload.get("channel", {}).get("id")
    user_id = payload.get("user", {}).get("id")
    
    log_message(f"Interactive action '{action_id}' clicked by user '{user_id}' in channel '{channel_id}' for thread '{thread_ts}'")

    if thread_ts not in INCIDENT_STATE:
        log_message(f"[WARNING] State for thread '{thread_ts}' not found in INCIDENT_STATE store.")
        return {
            "response_type": "ephemeral",
            "replace_original": False,
            "text": "⚠️ State for this incident could not be found (server may have restarted)."
        }

    state = INCIDENT_STATE[thread_ts]
    original_blocks = payload.get("message", {}).get("blocks", [])
    
    if action_id == "approve_fix":
        log_message(f"Fix approved for thread '{thread_ts}'. Updating Slack UI...")
        
        # Update the UI: Remove action buttons, replace with approved status context
        approved_blocks = [
            original_blocks[0], # The proposal text block
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"✅ *Fix Approved by <@{user_id}>.* Running Communications Officer..."
                    }
                ]
            }
        ]
        
        try:
            slack_client.chat_update(
                channel=channel_id,
                ts=message_ts,
                blocks=approved_blocks,
                text="Fix Approved"
            )
        except Exception as e:
            log_message(f"[ERROR] Failed to update Slack UI to Approved: {e}")

        # Queue Stage 2: Finalize communications and generate post-mortem in background
        background_tasks.add_task(process_comms_finalization, channel_id, thread_ts, state["logs"], state["resolution"])
        
    elif action_id == "deny_fix":
        log_message(f"Fix denied for thread '{thread_ts}'. Updating Slack UI...")
        
        # Update UI: Remove buttons, show denied context
        denied_blocks = [
            original_blocks[0], # The proposal text block
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"❌ *Fix Denied by <@{user_id}>.* Incident resolution cancelled."
                    }
                ]
            }
        ]
        
        try:
            slack_client.chat_update(
                channel=channel_id,
                ts=message_ts,
                blocks=denied_blocks,
                text="Fix Denied"
            )
        except Exception as e:
            log_message(f"[ERROR] Failed to update Slack UI to Denied: {e}")
            
        # Remove incident from state store
        INCIDENT_STATE.pop(thread_ts, None)
        
    return {"status": "ok"}

@app.get("/")
def health_check():
    return {"status": "healthy", "service": "slack-gateway"}
