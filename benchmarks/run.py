import asyncio
import json

from agents.prompts import BENCHMARK, ANSWERS
from agents.protocol import object_from
from orchestrator.memory import emit
from orchestrator.models import Scheduler, inventory
from orchestrator.process import InferenceError


async def benchmark(db, settings, stopped, local_only=False, model_ids=None):
    scheduler = Scheduler(settings, stopped)
    deadline = asyncio.get_running_loop().time() + settings["max_elapsed_seconds"]
    models = inventory()
    selected = [m for m in models if m["provider"] != "codex_manual"
                and (not local_only or m["provider"] != "antigravity")
                and (not model_ids or m["id"] in model_ids)]

    async def check(model):
        try:
            raw, metrics = await scheduler.infer(model, BENCHMARK, deadline)
        except (InferenceError, OSError, ValueError) as err:
            return {"id": model["id"], "status": "unavailable", "reason": str(err)}
        try:
            data = object_from(raw)
            answer = data.get("answers")
            valid = isinstance(answer, list) and len(answer) == 4 and all(type(x) in {int, float} for x in answer)
        except ValueError:
            valid, answer = False, None
        score = sum(x == y for x, y in zip(answer, ANSWERS)) if valid else 0
        routing_pass = None
        if model["role"] == "coordinator":
            try:
                routing, _ = await scheduler.infer(model,
                    'The sender and recipient are both present. Return only {"routing":"complete"}.', deadline)
                routing_pass = object_from(routing) == {"routing": "complete"}
            except (ValueError, InferenceError, OSError):
                routing_pass = False
        return {"id": model["id"], "status": "completed", "json_reliable": valid,
                "routing_pass": routing_pass,
                "correct": score, "out_of": len(ANSWERS), "answers": answer if valid else None,
                "metrics": metrics, "raw_response": raw[:4096]}

    for result in await asyncio.gather(*(check(m) for m in selected)):
        print(json.dumps(emit(db, "benchmark", "benchmark_result", result)), flush=True)
