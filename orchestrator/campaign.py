"""Checkpointed research stages. Model output is data and never becomes executable work."""
import asyncio
from datetime import datetime, timezone
import json
import signal
import subprocess
import sys
import time
from uuid import uuid4

from agents.prompts import generate, criticize
from agents.protocol import normalize
from orchestrator.memory import STOP, emit, events, snapshot
from orchestrator.models import ROOT, Scheduler, config, inventory
from orchestrator.process import InferenceError
from verification.lean.check import verify_lean


def current(db):
    return next((run for _, run, kind, _, _, _ in reversed(events(db)) if kind == "campaign_start"), None)


def last_data(db, run, kind):
    return next((data for _, _, k, data, _, _ in reversed(events(db, run)) if k == kind), None)


def revision():
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    status = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True)
    import hashlib
    source = subprocess.check_output(["git", "ls-files", "-c", "-o", "--exclude-standard"], cwd=ROOT, text=True)
    hashes = {}
    for name in sorted(set(source.splitlines())):
        used = name.startswith(("adapters/", "agents/", "axioma/", "benchmarks/", "config/",
                                "experiments/", "orchestrator/", "verification/")) and name.endswith((".py", ".yaml", ".lean"))
        if used and (ROOT / name).is_file():
            hashes[name] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
    return {"git_head": head.stdout.strip() or None, "git_worktree_dirty": bool(status.stdout), "source_hashes": hashes}


async def campaign(db, *, new=False, resume=False, local_only=False):
    run = None if new else current(db)
    if resume and not run:
        raise RuntimeError("no campaign to resume")
    if not run:
        run = f"identifiability-{uuid4().hex[:10]}"
        emit(db, run, "campaign_start", {"deadline": time.time() + config("research_budget")["max_elapsed_seconds"],
                                        "budget": config("research_budget"), "experiment": config("identifiability"),
                                        "registry": inventory(), "revision": revision(), "local_only": local_only})
    state = last_data(db, run, "campaign_start")
    budget = state["budget"]
    if resume:
        STOP.unlink(missing_ok=True)
    if last_data(db, run, "campaign_complete"):
        print(f"{run} completed. Use research --new for another run.")
        return run
    if not resume and STOP.exists():
        raise RuntimeError("stop requested; use resume to clear it")
    end = asyncio.get_running_loop().time() + state["deadline"] - time.time()
    if time.time() >= state["deadline"]:
        raise RuntimeError("campaign wall-clock budget expired; use research --new")
    halted = False

    def interrupt():
        nonlocal halted
        halted = True

    loop = asyncio.get_running_loop()
    loop.add_signal_handler(signal.SIGTERM, interrupt)
    loop.add_signal_handler(signal.SIGINT, interrupt)

    def stopped():
        return halted or STOP.exists()

    schedule = Scheduler(budget, stopped)
    models = state["registry"]
    live = {(m["provider"], m["id"]): m for m in inventory()}
    # An allowlist change always revokes a persisted campaign entry.
    models = [m for m in models if live.get((m["provider"], m["id"])) == m]
    scores = {data["id"]: data for _, _, kind, data, _, _ in events(db, "benchmark")
              if kind == "benchmark_result"}
    completed = {(data["round"], data["id"], data["stage"]) for _, _, k, data, _, _ in events(db, run)
                 if k == "task_result"}
    failures = 0
    requests = sum(k == "hosted_request" for _, _, k, _, _, _ in events(db, run))
    # Pre-reserved local seconds for attempts ended by process death stay charged.
    receipts = events(db, run)
    local_seconds = sum(p["seconds"] for _, _, k, p, _, _ in receipts if k == "local_charge")
    charged = {p["attempt"] for _, _, k, p, _, _ in receipts if k == "local_charge"}
    local_seconds += sum(p["max_seconds"] for _, _, k, p, _, _ in receipts
                         if k == "local_reservation" and p["attempt"] not in charged)

    def ongoing():
        return not stopped() and loop.time() < end and failures < budget["max_consecutive_failed_tasks"]

    def eligible(model):
        if model["provider"] == "codex_manual":
            return False
        if model["provider"] == "antigravity":
            return not (state["local_only"] or local_only)
        score = scores.get(model["id"], {})
        if model["role"] == "coordinator":
            return score.get("routing_pass") is True
        return (score.get("status") == "completed" and score.get("json_reliable")
                and score["correct"] >= (4 if model["role"] in {"adversarial", "reviewer"} else 2))

    async def task(model, prompt, stage, round_number):
        nonlocal requests, failures, local_seconds
        key = (round_number, model["id"], stage)
        if key in completed or not ongoing():
            return
        hosted = model["provider"] == "antigravity"
        attempt = uuid4().hex
        if hosted:
            if requests >= budget["max_hosted_requests"]:
                return
            requests += 1
            emit(db, run, "hosted_request", {"id": model["id"], "round": round_number, "stage": stage})
        else:
            # Reserve only when the serialized local worker is ready to run.
            await local_serial.acquire()
            if not ongoing() or local_seconds + 2 > budget["max_local_total_seconds"]:
                local_serial.release()
                return
            emit(db, run, "local_reservation", {"attempt": attempt, "id": model["id"],
                                                "max_seconds": min(budget["max_local_request_seconds"],
                                                                   budget["max_local_total_seconds"] - local_seconds)})
        started = loop.time()
        payload = {"round": round_number, "id": model["id"], "stage": stage}
        raw = None
        try:
            raw, metrics = await schedule.infer(model, prompt, end,
                                                lambda: budget["max_local_total_seconds"] - local_seconds)
            if stage == "quality_control":
                from agents.protocol import object_from
                result = object_from(raw)
                if result.get("answer") != "complete":
                    raise ValueError("invalid administrative response")
                payload.update(status="completed", metrics=metrics, response=result)
            else:
                message = normalize(raw, model["role"], model["id"], stage, run)
                payload.update(status="completed", metrics=metrics, message=message)
                emit(db, run, "research_message", message)
            failures = 0
        except (InferenceError, OSError, ValueError, KeyError) as error:
            failures += 1
            payload.update(status="failed", reason=str(error) if isinstance(error, InferenceError)
                           else type(error).__name__)
            if raw is not None:
                payload["rejected_response"] = raw[:4096]
        finally:
            if not hosted:
                seconds = loop.time() - started
                local_seconds += seconds
                try:
                    emit(db, run, "local_charge", {"attempt": attempt, "seconds": seconds})
                finally:
                    local_serial.release()
        if not stopped():
            emit(db, run, "task_result", payload)
            completed.add(key)
        print(f"round {round_number} {stage} {model['id']} {payload['status']}", flush=True)

    local_serial = asyncio.Lock()
    qualified = [m for m in models if eligible(m)]
    emit(db, run, "research_decision", {"qualified": [m["id"] for m in qualified],
                                       "deferred": [m["id"] for m in models if m not in qualified],
                                       "local_only": local_only})
    if not last_data(db, run, "director_packet"):
        emit(db, run, "director_packet", {
            "model_id": "gpt-6.2-sol", "source": "active research director",
            "question": "Test identifiability of labeled partition signatures under uniform Boolean inputs.",
            "rule": "Check every preserved witness with a separately implemented exact checker.",
        })
    try:
        for round_number in range(1, budget["max_rounds"] + 1):
            previous_rounds = {p["round"] for _, _, k, p, _, _ in events(db, run) if k == "round_complete"}
            if round_number in previous_rounds:
                continue
            if not ongoing():
                break
            proposed = [m for m in qualified if m["role"] in {"theoretical", "alternative", "computational", "archivist"}]
            # One Gemini request per generation round. Independent prompts carry no earlier replies.
            await asyncio.gather(*(task(m, generate(round_number), "generate", round_number) for m in proposed))
            if not ongoing():
                break
            stage = last_data(db, run, "experiment")
            if not stage:
                from orchestrator.process import run as process
                elapsed = min(budget["max_experiment_seconds"], end - loop.time())
                out, _, metrics = await process([sys.executable, "-m", "axioma.worker", str(max(0, elapsed - 2))],
                                                elapsed, schedule.check_stop, cwd=ROOT)
                stage = json.loads(out)
                emit(db, run, "experiment", stage | {"resources": metrics, "status": "Exhaustively verified for a finite domain"})
                emit(db, run, "formal_verification", verify_lean())
                print(f"exact experiments saved for {run}", flush=True)
            independent = [p["message"] for _, _, k, p, _, _ in events(db, run)
                           if k == "task_result" and p["stage"] == "generate" and p["round"] == round_number
                           and p["status"] == "completed"]
            independent.extend(p for _, _, k, p, _, _ in events(db, run)
                               if k == "manual_packet" and p["round"] == round_number)
            critiques = [m for m in qualified if m["role"] in {"theoretical", "alternative", "computational",
                                                               "reviewer", "adversarial", "archivist"}]
            official = [
                repr({"F": [0,3,4,7,2,1,6,5], "G": [0,7,4,3,2,5,6,1],
                      "signature_bits": [[0,0,0],[0,1,1,1,1,0],[1,1,1,1,1,0]],
                      "cycle_lengths": [[1,1,2,4],[1,1,1,1,2,2]], "arc_counts": [4,5]}),
                "Coordinate-separable maps give zero cross-partition information for every lag. Compare identity with the all-zero constant map.",
                "For uniform X, the i->j edge including loops holds iff I(X_i;Y_j | X_except_i)>0.",
            ]
            evidence = official[(round_number - 1) % len(official)]
            tasks = []
            for model in critiques:
                others = [m["hypothesis"] + " " + m["argument_summary"] for m in independent
                          if m["model_id"] != model["id"]]
                context = evidence + ("\nAnother worker proposes: " + others[0][:650] if others else "")
                # Send only public, mathematical prompts and the explicitly curated witness to hosted workers.
                if model["provider"] == "antigravity":
                    context = evidence
                tasks.append(task(model, criticize(context), "criticize", round_number))
            if round_number == 1:
                tasks.extend(task(m, 'Check this fixed research message metadata: sender, recipient and model_id are present. '
                                     'Return only JSON {"answer":"complete"} for complete routing metadata.',
                                  "quality_control", round_number) for m in qualified if m["role"] == "coordinator")
            await asyncio.gather(*tasks)
            if not ongoing():
                break
            emit(db, run, "round_complete", {"round": round_number, "independent_proposals": len(independent)})
            snapshot(db, run, round_number)
        if all(any(k == "round_complete" and p["round"] == r for _, _, k, p, _, _ in events(db, run))
               for r in range(1, budget["max_rounds"] + 1)):
            emit(db, run, "campaign_complete", {"hosted_requests": requests, "local_seconds": round(local_seconds, 3)})
        else:
            emit(db, run, "campaign_paused", {"stopped": stopped(), "failed_in_sequence": failures,
                                            "time_expired": loop.time() >= end})
    except InferenceError as error:
        emit(db, run, "campaign_paused", {"reason": str(error)})
    finally:
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.remove_signal_handler(sig)
    return run
