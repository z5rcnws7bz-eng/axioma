import importlib.util
from pathlib import Path
import sys

from orchestrator.process import InferenceError, run


async def infer(model, prompt, timeout, monitor, budget):
    if importlib.util.find_spec("mlx_lm") is None:
        raise InferenceError("mlx_lm is unavailable in the project interpreter")
    directory = Path(model["resolved_path"]).parent
    if not (directory / "config.json").is_file():
        raise InferenceError("local MLX config is missing")
    # Run the installed package with a local path. No trust-remote-code option.
    out, err, stats = await run(
        [sys.executable, "-m", "mlx_lm.generate", "--model", str(directory),
         "--max-tokens", str(budget["max_output_tokens"]), "--prompt", prompt],
        timeout, monitor,
    )
    return out.strip(), stats
