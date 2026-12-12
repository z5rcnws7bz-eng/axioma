from collections import defaultdict
from pathlib import Path
import asyncio
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess

import psutil

from adapters.antigravity import client as gemini
from adapters.llama_cpp import client as llama
from adapters.mlx import client as mlx
from adapters.ollama import client as ollama
from orchestrator.process import InferenceError

ROOT = Path(__file__).resolve().parents[1]
LOCAL = {"ollama": ollama, "llama_cpp": llama, "mlx": mlx}


def config(name):
    # The checked-in files use the JSON subset of YAML.
    return json.loads((ROOT / "config" / f"{name}.yaml").read_text())


def inventory():
    models = config("model_registry")["models"]
    allowed = config("provider_allowlist")["providers"]
    for model in models:
        provider = model["provider"]
        if provider not in {*LOCAL, "antigravity", "codex_manual"} or model["id"] not in allowed.get(provider, []):
            raise ValueError(f"model {model['id']} outside provider allowlist")
        if provider == "antigravity" and not model["id"].startswith("gemini-"):
            raise ValueError("Antigravity inference requires an explicit Gemini ID")
        if provider == "ollama" and (model["id"].endswith("-cloud") or "/" in model["id"]):
            raise ValueError("remote Ollama models are outside the allowlist")
    return models


def pressure():
    out = subprocess.run(["memory_pressure", "-Q"], capture_output=True, text=True, timeout=2)
    match = re.search(r"free percentage:\s*(\d+)%", out.stdout)
    if not match:
        raise InferenceError("cannot measure macOS memory pressure")
    return int(match[1])


def available(model):
    provider = model["provider"]
    if provider == "codex_manual":
        return "manual packet"
    if provider == "antigravity":
        return "eligible" if model["discovered"] and shutil.which("agy") else "Gemini CLI or listed ID unavailable"
    if provider == "mlx" and not importlib.util.find_spec("mlx_lm"):
        return "mlx_lm unavailable"
    if provider == "llama_cpp" and not shutil.which("llama-cli"):
        return "llama-cli unavailable"
    if provider in {"mlx", "llama_cpp"} and not Path(model["path"]).expanduser().is_file():
        return "local weight file missing"
    if provider == "ollama":
        try:
            if not any(m["name"] == model["id"] and m["digest"] == model["digest"]
                       for m in ollama.inspect("/api/tags")["models"]):
                return "local Ollama weights or expected digest missing"
        except OSError:
            return "loopback Ollama unavailable"
    return "eligible"


def resolve(model):
    path = Path(model["path"]).expanduser()
    home = Path.home()
    roots = [home / "Bonsai-demo/models", home / "Downloads"]
    real = path.resolve(strict=True)
    if not any(real.is_relative_to(root) for root in roots):
        raise InferenceError("weight path outside the audited model directories")
    with real.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    if digest != model["sha256"]:
        raise InferenceError("local weight checksum differs from registry")
    if model["provider"] == "mlx":
        # Avoid loading custom model modules distributed alongside checkpoints.
        cfg = json.loads((real.parent / "config.json").read_text())
        if cfg.get("auto_map") or cfg.get("model_file"):
            raise InferenceError("checkpoint requires custom model code")
        if any(p.is_symlink() for p in real.parent.iterdir()):
            raise InferenceError("MLX directory contains unpinned symlinks")
    return model | {"resolved_path": str(real)}


class Scheduler:
    def __init__(self, settings, stopped):
        self.budget = settings
        self.stopped = stopped
        self.local = asyncio.Lock()
        self.hosted = asyncio.Semaphore(settings["hosted_concurrency"])
        self.psutil_peak = defaultdict(int)
        self.pressure_min = 100
        self.swap_base = 0

    async def infer(self, model, prompt, deadline, local_remaining=None):
        mode = model["provider"]
        if mode == "codex_manual":
            raise InferenceError("Codex director uses imported manual packets")
        hosted = mode == "antigravity"
        async with self.hosted if hosted else self.local:
            status = available(model)
            if status != "eligible":
                raise InferenceError(status)
            if self.stopped():
                raise InferenceError("stop requested")
            timeout = min(deadline - asyncio.get_running_loop().time(),
                          self.budget["max_hosted_request_seconds" if hosted else "max_local_request_seconds"])
            if not hosted and local_remaining is not None:
                timeout = min(timeout, local_remaining())
            if timeout < 2:
                raise InferenceError("time budget exhausted")
            if hosted:
                return await gemini.infer(model, prompt, timeout, self.check_stop)
            if mode in {"mlx", "llama_cpp"}:
                self.guard_start(model)
                model = await asyncio.to_thread(resolve, model)
            self.guard_start(model)
            self.psutil_peak.clear()
            self.swap_base = psutil.swap_memory().used
            self.pressure_min = pressure()
            try:
                body, stats = await LOCAL[mode].infer(model, prompt, timeout, self.monitor, self.budget)
            finally:
                self.check_stop()
            stats.update({"min_pressure_free_percent_sampled": self.pressure_min,
                          "swap_growth_bytes": psutil.swap_memory().used - self.swap_base,
                          "ollama_runner_peak_rss_bytes_sampled": self.psutil_peak.get("ollama"),
                          "ollama_peak_reported_model_bytes": self.psutil_peak.get("ollama_model")})
            return body, stats

    def check_stop(self):
        if self.stopped():
            raise InferenceError("stop requested")

    def guard_start(self, model):
        reserve = self.budget["memory_start_reserve_bytes"]
        if model["bytes"] + reserve > min(self.budget["max_model_memory_bytes"],
                                          psutil.virtual_memory().available):
            raise InferenceError("deferred for insufficient measured memory headroom")
        if pressure() < self.budget["min_macos_pressure_free_percent"]:
            raise InferenceError("deferred for macOS memory pressure")

    def monitor(self):
        self.check_stop()
        self.pressure_min = min(self.pressure_min, pressure())
        swap_growth = psutil.swap_memory().used - self.swap_base
        try:
            model_bytes = sum(m["size"] for m in ollama.inspect("/api/ps")["models"])
            self.psutil_peak["ollama_model"] = max(self.psutil_peak["ollama_model"], model_bytes)
        except (OSError, KeyError):
            model_bytes = 0
        rss = 0
        for process in psutil.process_iter(["name", "cmdline", "memory_info"], ad_value=None):
            args = process.info["cmdline"] or []
            if process.info["name"] in {"ollama", "llama-cli", "ollama_llama_server"} and (
                "runner" in args or process.info["name"] != "ollama"
            ) and process.info["memory_info"]:
                rss += process.info["memory_info"].rss
        self.psutil_peak["ollama"] = max(self.psutil_peak["ollama"], rss)
        if (max(model_bytes, rss) > self.budget["max_model_memory_bytes"]
                or self.pressure_min < self.budget["min_macos_pressure_free_percent"]
                or swap_growth > self.budget["max_swap_growth_bytes"]
                or psutil.virtual_memory().available < self.budget["memory_runtime_reserve_bytes"]):
            raise InferenceError("stopped inference at measured memory or swap limit")
