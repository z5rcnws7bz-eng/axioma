"""Compile the explicit Lean witness when available and inspect reported axioms."""
from pathlib import Path
import re
import shutil
import subprocess

SOURCE = Path(__file__).with_name("Witness.lean")
FOUNDATIONAL = {"propext", "Classical.choice", "Quot.sound"}


def verify_lean():
    project_executable = SOURCE.parents[2] / ".toolchains/lean-4.19.0-darwin_aarch64/bin/lean"
    executable = str(project_executable) if project_executable.is_file() else shutil.which("lean")
    if not executable:
        return {"status": "unavailable", "reason": "lean not on PATH"}
    version = subprocess.run([executable, "--version"], check=True, capture_output=True, text=True, timeout=10)
    if re.search(r"\b(sorry|admit|axiom|opaque)\b", SOURCE.read_text()):
        raise ValueError("forbidden incomplete proof or new axiom")
    check = subprocess.run([executable, SOURCE.name], cwd=SOURCE.parent, capture_output=True, text=True, timeout=20)
    expected = {"differentArcCounts", "twoStepDifference", "sameEncodedCuts", "differentFixedCounts",
                "periodThree", "allLagGraphWitness", "antipodalPeriodTwo", "antipodalCutEquality",
                "antipodalGraphsAndFixedPoints"}
    found = set()
    for name, axioms in re.findall(r"'(\w+)' (?:depends on axioms: \[(.*?)\]|does not depend on any axioms)", check.stdout):
        if set(axioms.split(", ")) - FOUNDATIONAL - {""}:
            raise ValueError(f"unexpected Lean dependencies for {name}")
        found.add(name)
    if check.returncode or found != expected:
        return {"status": "failed", "version": version.stdout.strip(),
                "output": (check.stdout + check.stderr)[:3000]}
    return {"status": "Formally verified", "version": version.stdout.strip(),
            "mathlib": "not imported", "output": check.stdout}
