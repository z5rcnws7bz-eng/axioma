"""Only these fields pass from model text into an AXIOMA research message."""
from datetime import datetime, timezone
import json
import re
from uuid import uuid4

TEXT = ("hypothesis", "argument_summary", "mathematical_derivation", "requested_action")
LIST = ("definitions", "assumptions", "evidence", "counterexamples", "unresolved_questions")


def object_from(text):
    text = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", text.strip())
    value = json.loads(text)
    if not isinstance(value, dict):
        raise ValueError("structured response is not a JSON object")
    return value


def normalize(raw, sender, model_id, task, campaign, recipient="director"):
    data = object_from(raw)
    output = {}
    for key in TEXT:
        value = data.get(key, "")
        if not isinstance(value, str):
            raise ValueError(f"{key} requires a string")
        output[key] = value[:4000]
    for key in LIST:
        value = data.get(key, [])
        if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
            raise ValueError(f"{key} requires a list of strings")
        output[key] = [item[:1000] for item in value[:20]]
    if not any(output[k] for k in TEXT[:3]):
        raise ValueError("research response has no mathematical content")
    return output | {
        "message_id": str(uuid4()), "campaign_id": campaign, "sender": sender,
        "recipient": recipient, "model_id": model_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(), "task_type": task,
        "verification_status": "Proposed conjecture" if task == "generate" else "Proof under review",
    }


FORM = ('Reply with one compact JSON object using string keys "hypothesis", "argument_summary", '
        '"mathematical_derivation", "requested_action" and optional lists of strings "definitions", '
        '"assumptions", "evidence", "counterexamples", "unresolved_questions". '
        'No markdown, tool calls or code execution. Aim for at most 180 words.')
