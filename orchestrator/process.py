"""Bounded subprocesses. All executables and arguments are constructed by adapters."""
import asyncio
import os
import signal
import time

import psutil


class InferenceError(RuntimeError):
    pass


async def run(args, timeout, monitor, *, data=None, cwd=None, env=None):
    start = time.monotonic()
    proc = await asyncio.create_subprocess_exec(
        *args, cwd=cwd, env=env, stdin=asyncio.subprocess.PIPE if data is not None else asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, start_new_session=True,
    )
    pending = asyncio.create_task(proc.communicate(data))
    peak = 0
    try:
        while True:
            remain = start + timeout - time.monotonic()
            if remain <= 0:
                raise InferenceError("request timed out")
            if await asyncio.wait({pending}, timeout=min(0.5, remain)) == ({pending}, set()):
                break
            monitor()
            try:
                root = psutil.Process(proc.pid)
                peak = max(peak, sum(p.memory_info().rss for p in [root, *root.children(recursive=True)]))
            except psutil.Error:
                pass
        raw, err = pending.result()
        if proc.returncode:
            # No raw CLI error is written to persistent memory. Represent known error classes.
            lower = err.lower() + raw.lower()
            reason = next((key for key in (b"unauthenticated", b"not logged in", b"quota",
                          b"timeout", b"unknown model", b"unsupported", b"permission denied",
                          b"failed to load model") if key in lower), None)
            raise InferenceError(f"{args[0]} exited {proc.returncode}" +
                                 (f" ({reason.decode()})" if reason else ""))
        if max(len(raw), len(err)) > 512_000:
            raise InferenceError("runtime output exceeds response budget")
        return raw.decode(errors="replace"), err.decode(errors="replace"), {
            "wall_seconds": round(time.monotonic() - start, 3),
            "peak_child_rss_bytes_sampled": peak or None,
        }
    finally:
        if not pending.done():
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            await pending
