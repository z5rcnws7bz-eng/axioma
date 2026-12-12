"""Prepaid sign-in CLI, explicit model, text-only request in an empty workspace."""
import json
import os
import tempfile

from orchestrator.process import run

INPUT_ENV = ("HOME", "USER", "LOGNAME", "PATH", "TMPDIR", "LANG", "LC_ALL", "TERM")
DENY = [f"{kind}(*)" for kind in
        ("read_file", "write_file", "command", "read_url", "execute_url", "download_url", "mcp")]


async def infer(model, prompt, timeout, monitor):
    env = {name: os.environ[name] for name in INPUT_ENV if name in os.environ}
    settings = {"modelProvider": "", "toolPermission": "strict", "historySize": 0,
                "permissions": {"deny": DENY}}
    with tempfile.TemporaryDirectory(prefix="axioma-standalone-") as work:
        args = ["agy", "--model", model["id"], "--sandbox", "--mode", "plan",
                "--disable-slash-commands", "--print-timeout", f"{max(1, int(timeout - 2))}s",
                "--settings", json.dumps(settings), "--output-format", "text", "--print", prompt]
        out, _, metrics = await run(args, timeout, monitor, cwd=work, env=env)
    return out.strip(), metrics
