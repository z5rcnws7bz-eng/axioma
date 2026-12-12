import json
import urllib.request

from orchestrator.process import InferenceError, run

BASE = "http://127.0.0.1:11434"
_DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def inspect(endpoint):
    with _DIRECT.open(BASE + endpoint, timeout=3) as response:
        return json.load(response)


async def post(endpoint, payload, timeout, monitor):
    output, _, _ = await run(
        ["curl", "-q", "--silent", "--show-error", "--fail", "--noproxy", "*",
         "-H", "Content-Type: application/json", "--data-binary", "@-", BASE + endpoint],
        timeout, monitor, data=json.dumps(payload).encode(),
    )
    return json.loads(output)


async def infer(model, prompt, timeout, monitor, budget):
    model_id = model["id"]
    if not any(m["name"] == model_id and m["digest"] == model["digest"]
               for m in inspect("/api/tags")["models"]):
        raise InferenceError("explicit Ollama model digest is absent or changed")
    running = inspect("/api/ps")["models"]
    if running:
        raise InferenceError("Ollama already has a resident model; preserving the existing session")
    payload = {"model": model_id, "messages": [{"role": "user", "content": prompt}],
               "stream": False, "format": "json", "think": False, "keep_alive": 0,
               "options": {"seed": 73, "temperature": 0, "num_ctx": budget["context_tokens"],
                           "num_predict": budget["max_output_tokens"]}}
    try:
        result = await post("/api/chat", payload, timeout, monitor)
    except BaseException:
        # Best-effort target-specific cleanup if the request was interrupted mid-load.
        try:
            await post("/api/generate", {"model": model_id, "keep_alive": 0}, 3, lambda: None)
        except Exception:
            pass
        raise
    if result.get("model") != model_id:
        raise InferenceError("Ollama responded under a different model ID")
    seconds = result.get("eval_duration", 0) / 1e9
    return result["message"]["content"], {
        "wall_seconds": result.get("total_duration", 0) / 1e9,
        "load_seconds": result.get("load_duration", 0) / 1e9,
        "generated_tokens": result.get("eval_count"),
        "tokens_per_second": result.get("eval_count", 0) / seconds if seconds else None,
        "finish": result.get("done_reason"),
    }
