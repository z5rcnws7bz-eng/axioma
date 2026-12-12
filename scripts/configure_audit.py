"""Capture machine facts and local manifests without accessing auth configuration."""
import hashlib
import importlib.util
import json
import platform
from pathlib import Path
import re
import shutil
import subprocess
from urllib.request import urlopen

import psutil

root = Path(__file__).resolve().parents[1]
home = Path.home()


def command(*args):
    if not shutil.which(args[0]):
        return "Unavailable"
    out = subprocess.run(args, capture_output=True, text=True, timeout=30)
    return (out.stdout.strip() or out.stderr.strip().splitlines()[0]) if out.returncode == 0 else "Unavailable"


def write(name, data):
    (root / "config" / f"{name}.yaml").write_text(json.dumps(data, indent=2) + "\n")


def checksum(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


with urlopen("http://127.0.0.1:11434/api/tags", timeout=4) as response:
    inventory = {m["name"]: m for m in json.load(response)["models"]}
models = []
for role, model_id, aliases in (
    ("alternative", "mimo-v2.6:9b-q4_K_M", []),
    ("computational", "qwen3.5:9b", ["qwen35-code:latest"]),
    ("archivist", "qwen3:4b-instruct-2507-q4_K_M", ["ple-qwen-dev:latest"]),
    ("coordinator", "qwen3:1.7b", ["ple-qwen-smoke:latest"]),
):
    model = inventory[model_id]
    models.append(dict(role=role, provider="ollama", id=model_id, independence_group=model_id,
                       bytes=model["size"], digest=model["digest"],
                       aliases={s: inventory[s]["digest"] for s in aliases}))
for role, provider, group, model_id, file in (
    ("reviewer", "llama_cpp", "bonsai-2.5-27b", "bonsai-2.5-27b-pq2-mtp",
     "Bonsai-demo/models/bonsai25-gguf/27B/Ternary-Bonsai-2.5-27B-PQ2_0-mtp.gguf"),
    ("reviewer", "mlx", "bonsai-2.5-27b", "bonsai-2.5-27b-mlx-2bit",
     "Bonsai-demo/models/Ternary-Bonsai-2.5-27B-mlx-2bit/model.safetensors"),
    ("adversarial", "llama_cpp", "qwen3.8-9b-distill", "qwen3.8-9b-distill-mtp-q4",
     "Downloads/Qwen3.8-9B-Distill-uncensored-heretic-MTP-Q4_K_M.gguf"),
):
    path = home / file
    models.append(dict(role=role, provider=provider, id=model_id, independence_group=group,
                       path="~/" + file, bytes=path.stat().st_size if path.is_file() else 0,
                       sha256=checksum(path) if path.is_file() else None))
gemini_list = command("agy", "models")
gemini_ids = re.findall(r"^([a-z0-9-]+)\t", gemini_list, re.M)
models.extend([
    dict(role="theoretical", provider="antigravity", id="gemini-4-hydrogen-low",
         independence_group="gemini-4-hydrogen", discovered="gemini-4-hydrogen-low" in gemini_ids),
    dict(role="director", provider="codex_manual", id="gpt-6.2-sol", independence_group="codex"),
])
write("model_registry", {"schema": 1, "models": models, "discoverable_gemini_ids": gemini_ids,
                         "excluded": ["facebook/esm2_t6_8M_UR50D"]})
write("provider_allowlist", {"providers": {p: [m["id"] for m in models if m["provider"] == p]
                                          for p in sorted({m["provider"] for m in models})}})
hardware = {"os": command("sw_vers", "-productVersion"), "build": command("sw_vers", "-buildVersion"),
            "arch": platform.machine(), "chip": command("sysctl", "-n", "machdep.cpu.brand_string"),
            "physical_bytes": psutil.virtual_memory().total, "available_bytes": psutil.virtual_memory().available,
            "memory_pressure": command("memory_pressure", "-Q"),
            "swap_used_bytes": psutil.swap_memory().used, "disk_available_bytes": shutil.disk_usage(root).free}
write("hardware_profile", hardware)
tools = {"Python (project)": platform.python_version(), "Git": command("git", "--version"),
         "Ollama": command("ollama", "--version"), "llama.cpp": command("llama-cli", "--version"),
         "Antigravity": command("agy", "--version"), "Codex": command("codex", "--version"),
         "Lean": command("lean", "--version"), "Lake": command("lake", "--version"),
         "Mathlib": "Unavailable in project", "SageMath": command("sage", "--version"),
         "LaTeX": command("pdflatex", "--version").splitlines()[0]}
from importlib.metadata import version
for package, module in (("mlx", "mlx"), ("mlx-lm", "mlx_lm"), ("sympy", "sympy"), ("z3-solver", "z3"),
                        ("networkx", "networkx"), ("numpy", "numpy"), ("scipy", "scipy"),
                        ("ipykernel", "ipykernel"), ("nbclient", "nbclient"), ("matplotlib", "matplotlib")):
    tools[package] = version(package) if importlib.util.find_spec(module) else "Unavailable in project"
report = ["# Environment audit", "", "Initial workstation inspection and project-local dependency audit.",
          "", "## Hardware", "", *[f"- **{k}** | {v}" for k, v in hardware.items()],
          "", "## Tools", "", *[f"- **{k}** | {v.splitlines()[0]}" for k, v in tools.items()],
          "", "System Python was 3.14.7. Python 3.11.17 was also found in the Bonsai demo environment.",
          "The project uses Python 3.12.16. System Jupyter was found; project notebooks use ipykernel and nbclient.",
          "", "## Model inventory", "", *[f"- {m['name']} | {m['digest']} | {m['size']} bytes"
                                            for m in inventory.values()],
          "", "Gemini IDs advertised by `agy models` | " + ", ".join(gemini_ids),
          "", "`agy --help` reports explicit model selection, noninteractive print, timeout, sandbox, and session settings.",
          "`codex --help` reports noninteractive execution. The active Codex environment serves as director via manual packets.",
          "Ollama API binds to the literal localhost endpoint in AXIOMA. External GGUF and MLX weights are pinned by SHA-256.",
          "Live inference and quality results are recorded separately by the benchmark. Discovery alone establishes inventory.",
          "Memory and disk availability are snapshots. Installed weights are outside the generated-results storage budget.",
          "The three Ollama aliases share parameters with their canonical entries. Both Bonsai formats are one reviewer.",
          "ESM2 is outside the mathematical reasoning allowlist."]
(root / "reports/environment_audit.md").write_text("\n".join(report) + "\n")
