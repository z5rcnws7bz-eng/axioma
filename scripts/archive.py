"""Build deterministic source/evidence archives from an explicit repository allowlist."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
MANUSCRIPT = ROOT / "manuscript"
RELEASE = MANUSCRIPT / "releases"


def selected(*paths):
    out = set()
    for item in paths:
        p = ROOT / item
        parts = [p] if p.is_file() else p.rglob("*")
        for x in parts:
            relative = x.relative_to(ROOT)
            if x.is_file() and not x.is_symlink() and not any(
                name in {"__pycache__", "releases", "build", ".DS_Store", ".git", ".venv"} for name in relative.parts
            ) and x.suffix not in {".pyc", ".sqlite3", ".lock"}:
                out.add(relative)
    return out


def archive(name, files):
    with ZipFile(RELEASE / f"{name}_v0.3.zip", "w", compression=ZIP_DEFLATED) as dest:
        for relative in sorted(files, key=str):
            entry = ZipInfo(str(relative), (2026, 12, 12, 0, 0, 0))
            entry.compress_type = ZIP_DEFLATED
            entry.external_attr = ((ROOT / relative).stat().st_mode & 0o777) << 16
            dest.writestr(entry, (ROOT / relative).read_bytes())
    with ZipFile(RELEASE / f"{name}_v0.3.zip") as dest:
        assert dest.testzip() is None


latex = selected("manuscript")
proofs = selected("verification/lean", "verification/exact", "verification/symbolic",
                  "verification/claim_registry.tsv", "mathematics/theorems", "reports/formal_verification.json")
source = selected("README.md", "LICENSE", "CITATION.cff", "REPRODUCIBILITY.md", "AGENTS.md", "RESEARCH_CHARTER.md", "CHANGELOG.md", "Makefile", "pyproject.toml",
                  "requirements.lock.txt", "scripts", "axioma", "agents", "adapters", "orchestrator", "experiments",
                  "verification", "mathematics", "notebooks", "config", "benchmarks", "datasets", "tests",
                  "literature", "reports", "figures", ".github", "memory/.gitkeep", "logs/.gitkeep")
archive("LaTeX_Source", latex | selected("reports/v0.2_reviewer_revisions.md"))
archive("Formal_Proofs", proofs)
archive("Reproducibility_Package", source | latex | selected(".gitignore"))
archive("Scientific_Figures", selected("figures", "scripts/figures.py", "datasets/synthetic/identifiability.json",
                                        "datasets/synthetic/rank_fibers_n3.json", "datasets/synthetic/rank_fibers_n4.json",
                                        "datasets/synthetic/all_lag_n4_linear_affine.json",
                                        "datasets/synthetic/all_lag_n4_antipodal.json"))
manifest = ["# Version 0.3 Release", "", "| File | SHA-256 |", "|---|---|"]
for p in sorted(RELEASE.glob("*_v0.3.*")):
    manifest.append(f"| [{p.name}]({p.name}) | {sha256(p.read_bytes()).hexdigest()} |")
(RELEASE / "INDEX.md").write_text("\n".join(manifest) + "\n")
