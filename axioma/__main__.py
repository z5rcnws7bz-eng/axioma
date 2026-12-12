import argparse
import asyncio
import json
from pathlib import Path
import sys

from agents.prompts import generate
from agents.protocol import normalize
from benchmarks.run import benchmark
from orchestrator.campaign import campaign, current, last_data
from orchestrator.memory import STOP, emit, events, verify_chain, writer, reader
from orchestrator.models import ROOT, available, config, inventory
from orchestrator.report import render
from verification.exact.check import verify
from verification.lean.check import verify_lean


def main():
    parser = argparse.ArgumentParser(prog="python -m axioma")
    commands = parser.add_subparsers(dest="command", required=True)
    for cmd in ("doctor", "models", "verify", "status", "report", "stop"):
        commands.add_parser(cmd)
    bench = commands.add_parser("benchmark")
    bench.add_argument("--local-only", action="store_true")
    bench.add_argument("--model", action="append", dest="model_ids")
    research = commands.add_parser("research")
    research.add_argument("--campaign", choices=["identifiability"], required=True)
    research.add_argument("--new", action="store_true")
    research.add_argument("--local-only", action="store_true")
    resume = commands.add_parser("resume")
    resume.add_argument("--local-only", action="store_true")
    packet = commands.add_parser("packet")
    packet.add_argument("--model", required=True)
    packet.add_argument("--round", type=int, choices=(1, 2, 3), default=1)
    packet.add_argument("--import-response", type=Path)
    args = parser.parse_args()
    if args.command == "stop":
        STOP.parent.mkdir(parents=True, exist_ok=True)
        STOP.touch()
        print("Stop requested. Resume clears the stop signal.")
        return
    if args.command == "doctor":
        print((ROOT / "reports" / "environment_audit.md").read_text())
        print("\nLive model preflight")
        for m in inventory():
            print(f"{m['id']}: {available(m)}")
        return
    if args.command == "models":
        print(json.dumps([m | {"preflight": available(m)} for m in inventory()], indent=2))
        return
    if args.command == "packet":
        model = next((m for m in inventory() if m["id"] == args.model
                      and m["provider"] in {"antigravity", "codex_manual"}), None)
        if model is None:
            parser.error("choose an allowed hosted model ID")
        if not args.import_response:
            print(generate(args.round))
            return
    connect = reader if args.command in {"verify", "status"} else writer
    with connect() as db:
        run = current(db)
        if args.command == "benchmark":
            STOP.unlink(missing_ok=True)
            if args.model_ids and set(args.model_ids) - {m["id"] for m in inventory()}:
                parser.error("--model requires explicitly allowlisted IDs")
            asyncio.run(benchmark(db, config("research_budget"), STOP.exists, args.local_only, args.model_ids))
        elif args.command in {"research", "resume"}:
            run = asyncio.run(campaign(db, new=getattr(args, "new", False),
                                       resume=args.command == "resume", local_only=args.local_only))
            if last_data(db, run, "experiment"):
                print(render(db, run))
        elif args.command == "packet":
            if not run:
                raise ValueError("start a campaign before importing a packet")
            if args.import_response.stat().st_size > 65536:
                raise ValueError("manual response exceeds packet size limit")
            message = normalize(args.import_response.read_text(), model["role"], model["id"], "generate", run)
            emit(db, run, "manual_packet", message | {"round": args.round, "provenance": "user supplied"})
            print(message["message_id"])
        elif args.command == "verify":
            if not run:
                raise ValueError("no campaign to verify")
            data = last_data(db, run, "experiment")
            if not data:
                raise ValueError("campaign has no saved experiment")
            print(json.dumps({"event_chain_tip": verify_chain(db), "witnesses": verify(data["results"]),
                              "lean": verify_lean()}, indent=2))
        elif args.command == "status":
            rows = events(db, run) if run else []
            print(json.dumps({"campaign": run, "stop_requested": STOP.exists(),
                              "completed": any(k == "campaign_complete" for _, _, k, _, _, _ in rows),
                              "rounds": [p["round"] for _, _, k, p, _, _ in rows if k == "round_complete"],
                              "last_stage": rows[-1][2] if rows else None}, indent=2))
        elif args.command == "report":
            print(render(db, run))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
