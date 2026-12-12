import re

from orchestrator.process import run


async def infer(model, prompt, timeout, monitor, budget):
    out, err, stats = await run(
        ["llama-cli", "--model", model["resolved_path"], "--ctx-size", str(budget["context_tokens"]),
         "--n-predict", str(budget["max_output_tokens"]), "--temp", "0", "--seed", "73",
         "--single-turn", "--simple-io", "--no-display-prompt", "--no-context-shift",
         "--prompt", prompt], timeout, monitor,
    )
    load = re.search(r"load time\s*=\s*([\d.]+) ms", err)
    rate = re.search(r"(?<!prompt )eval time[^\n]+?([\d.]+) tokens per second", err)
    return out.strip(), stats | {"load_seconds": float(load[1]) / 1000 if load else None,
                                 "tokens_per_second": float(rate[1]) if rate else None}
