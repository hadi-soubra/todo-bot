from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
import anthropic
from supabase import create_client

app = Flask(__name__)

import os

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
ANTHROPIC_KEY = os.environ.get("ANTHROPIC_KEY")

# Setup
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
claude = anthropic.Anthropic(api_key=ANTHROPIC_KEY)

def get_tasks():
    result = supabase.table("tasks").select("*").eq("done", False).execute()
    return result.data

def add_task(task_text):
    supabase.table("tasks").insert({"task": task_text}).execute()

def mark_done(task_text):
    supabase.table("tasks").update({"done": True}).ilike("task", f"%{task_text}%").execute()

@app.route("/webhook", methods=["POST"])
def webhook():
    incoming_msg = request.form.get("Body", "").strip()
    tasks = get_tasks()
    tasks_text = "\n".join([f"- {t['task']}" for t in tasks]) if tasks else "No tasks yet."

    prompt = f"""You are a task management assistant. The user's current tasks are:
{tasks_text}

The user said: "{incoming_msg}"

Figure out what they want:
- If they want to ADD a task, reply exactly: ADD: <task description>
- If they want to MARK a task as done, reply exactly: DONE: <task description>
- If they want to KNOW their tasks, reply with a clean list
- If it's a general question about their tasks, answer it based on the list above

Keep replies short and friendly."""

    response = claude.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}]
    )
    reply = response.content[0].text.strip()

    if reply.startswith("ADD:"):
        task = reply[4:].strip()
        add_task(task)
        reply = f"Got it! Added: {task}"
    elif reply.startswith("DONE:"):
        task = reply[5:].strip()
        mark_done(task)
        reply = f"Marked as done: {task}"

    resp = MessagingResponse()
    resp.message(reply)
    return str(resp)

if __name__ == "__main__":
    app.run(debug=True)

