"""Build exact-data plots and LaTeX table from the campaign record."""
import csv
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from experiments.boolean_networks.campaign import F, G
from experiments.boolean_networks.core import attractors, iterate, signature
from verification.exact.check import basins, graph, signatures

BASE = Path(__file__).resolve().parents[1]
DEST = BASE / "figures"
MANU = BASE / "manuscript"
GRAY, ORANGE, INK = "#777777", "#9E3E20", "#202020"
plt.rcParams.update({"font.family": "STIXGeneral", "mathtext.fontset": "stix", "font.size": 10, "axes.spines.top": False,
                     "axes.spines.right": False, "text.color": INK, "pdf.fonttype": 42, "svg.fonttype": "none"})


def save(fig, stem):
    for suffix in ("pdf", "svg", "png"):
        p = DEST / f"{stem}.{suffix}"
        fig.savefig(p, dpi=320, bbox_inches="tight", pad_inches=.12)
        if suffix in {"pdf", "png"}:
            (MANU / "figures" / p.name).write_bytes(p.read_bytes())
    plt.close(fig)


COORDINATES = "abc"


def witness_evidence(data):
    """Read the saved witnesses and check their edges, cycles, and cut values."""
    named = data["results"][-1]["witnesses"]["different_graph_and_dynamics"]
    witnesses = dict(zip(("F", "G"), named, strict=True))
    for name, table in (("F", F), ("G", G)):
        observed = witnesses[name]
        assert tuple(observed["table"]) == table
        assert graph(table) == set(map(tuple, observed["edges"]))
        assert basins(table) == {tuple(cycle): size for cycle, size in observed["attractors"]}
        assert [[str(v) for v in group] for group in signatures(table)] == data["reversible_witness_exact_encoded"]
    return witnesses


def graphs(witnesses):
    # Pinned centers and matching node/edge sizes. Draw the reciprocal arcs in
    # opposite lanes using node ports. The invisible counterpart fixes routing.
    points = ((100, 112), (20, 28), (180, 28))
    positions = {"F": 0, "G": 245}
    edges = {name: set(map(tuple, w["edges"])) for name, w in witnesses.items()}
    changed = edges["F"] ^ edges["G"]
    assert changed == {(0, 2)} and changed <= edges["G"]
    lines = [
        "digraph interaction {",
        '  graph [bgcolor="white", splines=true, pad=0.04, outputorder=edgesfirst];',
        '  node [shape=circle, fixedsize=true, width=0.45, height=0.45, '
        'fontname="Times New Roman", fontsize=20, penwidth=1.2, style=filled, fillcolor=white];',
        f'  edge [color="{INK}", penwidth=1.7, arrowsize=0.86, weight=1];',
    ]
    for name, shift in positions.items():
        lines.append(f'  {name}_title [shape=plaintext, fixedsize=false, fontsize=21, '
                     f'pos="{100 + shift},166!", label=<<I>{name}</I>>];')
        for i, (x, y) in enumerate(points):
            label = COORDINATES[i]
            lines.append(f'  {name}_{label} [pos="{x + shift},{y}!", label=<<I>{label}</I>>];')
        for i, j in sorted(edges[name] | changed):
            source, target = f"{name}_{COORDINATES[i]}", f"{name}_{COORDINATES[j]}"
            style = ""
            if (i, j) in {(1, 2), (2, 1)}:
                # Explicit cubic lines keep the two opposite arrowheads visible.
                if i == 1:
                    tip, tail, c1, c2, end, y = 166, 34, 72, 124, 155, 36
                else:
                    tip, tail, c1, c2, end, y = 34, 166, 128, 76, 45, 20
                style = (f' [pos="e,{tip + shift},{y} {tail + shift},{y} '
                         f'{c1 + shift},{y} {c2 + shift},{y} {end + shift},{y}"]')
            elif i == j:
                source, target = source + ":nw", target + ":ne"
            elif (i, j) in changed:
                style = f' [style=dashed, color="{ORANGE}"]' if name == "G" else " [style=invis]"
            lines.append(f"  {source} -> {target}{style};")
    dot = DEST / "interaction.dot"
    dot.write_text("\n".join([*lines, "}"]) + "\n")
    layout = subprocess.check_output(["neato", "-n2", "-Tsvg", str(dot)], text=True)
    dimensions = re.search(r'<svg width="(\d+(?:\.\d+)?)pt" height="(\d+(?:\.\d+)?)pt"', layout)
    graph_width, graph_height = map(float, dimensions.groups())
    for name, width in (("interaction", 5.15), ("interaction_slide", 10.9)):
        svg = DEST / f"{name}.svg"
        height = width * graph_height / graph_width
        svg.write_text(layout.replace(dimensions[0], f'<svg width="{width}in" height="{height:.5f}in"', 1))
        pdf = DEST / f"{name}.pdf"
        png = DEST / f"{name}.png"
        subprocess.run(["rsvg-convert", "--format=pdf1.5", str(svg), "-o", str(pdf)], check=True)
        subprocess.run(["rsvg-convert", "--width", str(round(width * 300)), "--keep-aspect-ratio",
                        str(svg), "-o", str(png)], check=True)
        if name == "interaction":
            for output in (pdf, png):
                (MANU / "figures" / output.name).write_bytes(output.read_bytes())


def encoded_bits(value, sample_size):
    """Convert a power-of-two rational 2^(N I) to an exact bit count."""
    numerator, denominator = value.as_integer_ratio()
    assert all(n > 0 and n & (n - 1) == 0 for n in (numerator, denominator))
    return Fraction(numerator.bit_length() - denominator.bit_length(), sample_size)


def lags(witnesses):
    rows = []
    for lag in (1, 2):
        conditional = {}
        for name, record in witnesses.items():
            table = tuple(record["table"])
            powered = iterate(table, lag)
            primary = signature(powered)
            assert primary == signatures(powered)
            conditional[name] = primary[2]
        for name, values in conditional.items():
            for mask, ratio in enumerate(values, 1):
                source = "{" + ", ".join(c for i, c in enumerate(COORDINATES) if mask & (1 << i)) + "}"
                highlight = lag == 2 and name == "F" and ratio != conditional["G"][mask - 1]
                rows.append((lag, name, mask, source, str(encoded_bits(ratio, 8)), "yes" if highlight else "no"))

    with (DEST / "lag_signatures.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["lag", "network", "mask", "source_set", "bits", "highlight"])
        writer.writerows(rows)
    env = os.environ.copy()
    if (BASE / ".r-library").is_dir():
        env["R_LIBS_USER"] = str(BASE / ".r-library")
    subprocess.run(["Rscript", str(DEST / "lag_signatures.R"), str(DEST)], env=env, check=True)
    rasterizer = shutil.which("pdftocairo")
    if not rasterizer:
        rasterizer = (Path.home() / ".cache/codex-runtimes/codex-primary-runtime"
                      / "dependencies/native/poppler/poppler/bin/pdftocairo")
    font_config = Path("/opt/homebrew/etc/fonts/fonts.conf")
    if font_config.is_file():
        env.setdefault("FONTCONFIG_FILE", str(font_config))
    for name in ("lag_signatures", "lag_signatures_slide"):
        source = DEST / f"{name}.pdf"
        subprocess.run([rasterizer, "-png", "-singlefile", "-r", "300",
                        str(source), str(DEST / name)], env=env, check=True)
        subprocess.run([rasterizer, "-svg", str(source), str(DEST / f"{name}.svg")], env=env, check=True)
    for extension in ("pdf", "png"):
        name = f"lag_signatures.{extension}"
        (MANU / "figures" / name).write_bytes((DEST / name).read_bytes())


def witness_equations(witnesses):
    fig = plt.figure(figsize=(10.9, 0.55))
    for x, (name, record) in zip((0.225, 0.775), witnesses.items(), strict=True):
        table = record["table"]
        terms = [[i for i in range(3) if table[1 << i] & (1 << j)] for j in range(3)]
        assert all(y == sum((sum((state >> i) & 1 for i in inputs) % 2) << j
                            for j, inputs in enumerate(terms)) for state, y in enumerate(table))
        outputs = [r"\oplus ".join(COORDINATES[i] for i in inputs) or "0" for inputs in terms]
        equation = "$" + f"{name}(a,b,c)=(" + ",".join(outputs) + ")$"
        fig.text(x, 0.5, equation, ha="center", va="center", fontsize=25)
    for extension in ("pdf", "svg", "png"):
        fig.savefig(DEST / f"witness_equations.{extension}", dpi=320)
    plt.close(fig)


def cycles():
    fig, axs = plt.subplots(1,2,figsize=(7.3,3),layout="constrained")
    for ax,t,title in zip(axs,(F,G),("State cycles of F","State cycles of G")):
        ax.set(xlim=(-.45,4.0),ylim=(-.5,5.8),title=title)
        ax.axis("off")
        for row,(cycle,_) in enumerate(attractors(t)):
            yy=5-row
            for i,state in enumerate(cycle):
                ax.text(i,yy,str(state),ha="center",va="center",
                        bbox=dict(boxstyle="circle,pad=.27",fc="white",ec=INK))
                if i:
                    ax.annotate("",xy=(i-.21,yy),xytext=(i-.8,yy),arrowprops=dict(arrowstyle="->",color=INK))
            ax.text(len(cycle)-.62,yy,f"period {len(cycle)}",va="center",fontsize=8,
                    color=ORANGE if len(cycle)==4 else INK)
    save(fig,"cycles")


def disconnected_fiber_figure(evidence_directory):
    rf3 = json.loads((evidence_directory / "rank_fibers_n3.json").read_text())
    disc = rf3["disconnected_example"]
    sizes = [len(c) for c in disc["components"]]
    assert sorted(sizes) == [18, 62] and sum(sizes) == 80

    fig, axs = plt.subplots(1, 2, figsize=(7.6, 2.7), layout="constrained",
                            gridspec_kw={"width_ratios": [1.05, 1.35]})
    # Left panel: component sizes of the (1,1,1,1,1,1) fiber
    ax = axs[0]
    labels = ["Component 1\n(rep. $U$)", "Component 2\n(rep. $W$)"]
    bars = ax.barh([1, 0], sizes, color=[GRAY, ORANGE], height=0.52)
    ax.set_yticks([1, 0], labels)
    ax.set(xlim=(0, 76), xlabel="Invertible matrices in component",
           title="Fiber $r_M=(1,1,1,1,1,1)$ (80 matrices)")
    ax.set_axisbelow(True)
    ax.grid(axis="x", alpha=0.18)
    for bar, count in zip(bars, sizes, strict=True):
        ax.text(count + 1.5, bar.get_y() + bar.get_height() / 2, f"{count}",
                va="center", ha="left", fontsize=10, fontweight="bold")

    # Right panel: essential graphs of U and W
    ax = axs[1]
    ax.set(xlim=(-0.3, 4.3), ylim=(-0.35, 1.85), title="Representative essential graphs")
    ax.axis("off")

    def draw_node(x, y, lbl):
        ax.scatter([x], [y], s=420, fc="white", ec=INK, lw=1.2, zorder=4)
        ax.text(x, y, f"${lbl}$", ha="center", va="center", fontsize=11, zorder=5)

    def draw_arc(p1, p2, rad=0.0, color=INK):
        ax.annotate("", xy=p2, xytext=p1,
                    arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.25",
                                    color=color, lw=1.35, shrinkA=11, shrinkB=11,
                                    connectionstyle=f"arc3,rad={rad}"), zorder=3)

    # U graph on x in [0, 1.5]
    pts_u = {0: (0.75, 1.35), 1: (0.15, 0.25), 2: (1.35, 0.25)}
    ax.text(0.75, 1.72, r"$U$: cycle type $(1,1,3,3)$", ha="center", va="center", fontsize=9.5)
    for idx, pos in pts_u.items():
        draw_node(*pos, str(idx))
    for i, j in ((0, 2), (2, 1), (1, 0)):
        draw_arc(pts_u[i], pts_u[j], rad=0.12)

    # W graph on x in [2.5, 4.0]
    pts_w = {0: (3.25, 1.35), 1: (2.65, 0.25), 2: (3.85, 0.25)}
    ax.text(3.25, 1.72, r"$W$: cycle type $(1,7)$", ha="center", va="center", fontsize=9.5, color=ORANGE)
    for idx, pos in pts_w.items():
        draw_node(*pos, str(idx))
    for i, j, rad in ((0, 1, 0.16), (1, 0, 0.16), (1, 2, 0.16), (2, 1, 0.16)):
        draw_arc(pts_w[i], pts_w[j], rad=rad, color=ORANGE)
    # Self-loop at node 2 of W
    from matplotlib.patches import Arc
    loop = Arc((4.08, 0.25), 0.36, 0.36, angle=0, theta1=-135, theta2=135, color=ORANGE, lw=1.35, zorder=2)
    ax.add_patch(loop)
    ax.annotate("", xy=(3.96, 0.38), xytext=(4.04, 0.42),
                arrowprops=dict(arrowstyle="-|>,head_length=0.4,head_width=0.22", color=ORANGE, lw=1.35), zorder=3)

    save(fig, "disconnected_fiber")


def census(results, evidence_directory):
    fig, ax = plt.subplots(figsize=(6.4, 2.7), layout="constrained")
    freq = results[3]["maps_per_signature"]
    keys = sorted(map(int, freq))
    ax.bar(range(len(keys)), [freq[str(k)] for k in keys], color=GRAY, width=.72)
    ax.set_xticks(range(len(keys)), keys)
    ax.set(title="Three variables, reversible", xlabel="Categorical bucket (maps per class)",
           ylabel="Distinct classes")
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=.18)
    save(fig, "class_sizes")
    disconnected_fiber_figure(evidence_directory)
    fig,ax=plt.subplots(figsize=(7.2,3.1),layout="constrained")
    groups=[results[i] for i in (1,2,3)]
    for offset,key,color,label in ((-.18,"graphs",GRAY,"Multiple graph types"),
                                   (.18,"dynamics",ORANGE,"Multiple dynamical types")):
        ax.bar([i+offset for i in range(3)],[r["classes_with_multiple_"+key]/r["signature_classes"]
               for r in groups],width=.35,color=color,label=label)
    ax.set_xticks(range(3),["n = 2, all","n = 3, affine","n = 3, reversible"])
    ax.set(ylabel="Fraction of signature classes",ylim=(0,1.08))
    ax.legend(loc="upper left",frameon=False)
    save(fig,"class_ambiguity")
    names = {"unrestricted": "All Boolean maps", "affine": "Affine Boolean maps",
             "reversible": "Reversible Boolean maps"}
    entries = []
    for r in results:
        if "maps" not in r:
            continue
        domain = names[r["family"]] if r["exhaustive"] else "Unrestricted prefix (pilot)"
        entries.append({"n": r["n"], "domain": domain, "maps": r["maps"],
                        "s1_classes": r["s1_classes"], "signature_classes": r["signature_classes"],
                        "multiple_graphs": r["classes_with_multiple_graphs"],
                        "multiple_dynamics": r["classes_with_multiple_dynamics"],
                        "exhaustive": r["exhaustive"]})
    reversible = next(r for r in entries if r["n"] == 3 and r["domain"] == names["reversible"])
    caption = (f"{reversible['multiple_graphs']:,} of the {reversible['signature_classes']:,} reversible "
               "signature classes contain more than one interaction graph type.")
    (DEST / "census.json").write_text(json.dumps({"rows": entries, "caption": caption}, indent=2) + "\n")
    rows = [
        r"\begin{table}[htbp]\centering\small",
        r"\caption{Completed exact censuses. The last two columns count combined-signature classes "
        r"with multiple interaction graph isomorphism types or with multiple functional digraph isomorphism types "
        r"under arbitrary state relabeling, respectively. " + caption + "}",
        r"\label{tab:census}\begin{tabular}{@{}rlrrrrr@{}}\toprule",
        r"$n$ & Domain & Maps & $S_1$ & $S$ & Interaction graph & State digraph\\"
        r" & & & classes & classes & ambiguity & ambiguity\\\midrule",
    ]
    for r in entries:
        if not r["exhaustive"]:
            continue
        rows.append(f"{r['n']} & {r['domain']} & {r['maps']:,} & {r['s1_classes']:,} & "
                    f"{r['signature_classes']:,} & {r['multiple_graphs']:,} & {r['multiple_dynamics']:,}"
                    + r" \\")
    rows.append(r"\bottomrule\end{tabular}\end{table}")
    (MANU / "tables/census.tex").write_text("\n".join(rows) + "\n")
    followup_tables(evidence_directory)


def followup_tables(directory):
    def read(name):
        return json.loads((directory / f"{name}.json").read_text())

    fibers = [read(f"rank_fibers_n{n}") for n in (3, 4)]
    rows = [
        r"\begin{table}[htbp]\centering\small",
        r"\caption{Labeled rank-profile fibers on $\mathrm{GL}(n,\bits)$. Property rows count fibers on which the property is constant. Connected-fiber rows test the move graphs requiring invertible endpoints under inversion plus either arbitrary diagonal updates ($M\mapsto M+D$) or single diagonal-bit flips.}",
        r"\label{tab:rank-fibers}\begin{tabular}{@{}lrr@{}}\toprule",
        r"Quantity & $n=3$ & $n=4$\\\midrule",
    ]
    for label, key in (("Matrices enumerated", "matrices"), ("Labeled fibers", "fibers")):
        rows.append(label + f" & {fibers[0][key]:,} & {fibers[1][key]:,}" + r" \\")
    rows.append(r"\midrule")
    for label, key in (
        ("Labeled essential graph", "labeled_graph"), ("Essential graph isomorphism type", "graph_isomorphism"),
        ("Labeled loopless graph", "labeled_loopless_graph"), ("Loopless graph isomorphism type", "loopless_graph_isomorphism"),
        ("Arc count, including loops", "arc_count"), ("Strong connectivity", "strong_connectivity"),
        ("Permutation cycle type", "cycle_type"), ("Number of fixed points", "fixed_points"),
    ):
        a, b = (entry["constant_by_property"][key] for entry in fibers)
        rows.append(f"{label} & {a:,} & {b:,}" + r" \\")
    rows.append(r"\midrule")
    for label, key in (
        ("Connected fibers (arbitrary diagonal + inversion)", "single_diagonal_inverse_component"),
        ("Connected fibers (single diagonal-bit flip + inversion)", "single_bit_inverse_connected_fibers"),
    ):
        a, b = (entry[key] for entry in fibers)
        rows.append(f"{label} & {a:,} & {b:,}" + r" \\")
    rows.append(r"\bottomrule\end{tabular}\end{table}")
    (MANU / "tables/rank_fibers.tex").write_text("\n".join(rows) + "\n")

    baseline = read("all_lag_n4_linear_affine")
    nonlinear = read("all_lag_n4_antipodal")
    rows = [
        r"\begin{table}[htbp]\centering\small",
        r"\caption{Exhaustive all-lag counts within the indicated four-variable strongly connected reversible domains. The final columns count classes with multiple graph or cycle types.}",
        r"\label{tab:n4-lag}\begin{tabular}{@{}lrrrr@{}}\toprule",
        r"Domain & Maps & Classes & Multiple graphs & Multiple cycle types\\\midrule",
    ]
    for label, (n, c, g, d) in (
        *((key.capitalize(), (r["maps"], r["profiles"], r["multiple_graph_types"], r["multiple_cycle_types"]))
          for key, r in baseline.items()),
        ("Nonlinear antipodal", (nonlinear["nonlinear_strongly_connected"], nonlinear["profiles"],
                                 nonlinear["multiple_graph_types"], nonlinear["multiple_cycle_types"])),
    ):
        rows.append(f"{label} & {n:,} & {c:,} & {g:,} & {d:,}" + r" \\")
    rows.append(r"\bottomrule\end{tabular}\end{table}")
    (MANU / "tables/n4_lag.tex").write_text("\n".join(rows) + "\n")



if __name__=="__main__":
    data=json.loads((BASE/"datasets/synthetic/identifiability.json").read_text())
    witnesses = witness_evidence(data)
    graphs(witnesses)
    witness_equations(witnesses)
    cycles()
    lags(witnesses)
    census(data["results"], BASE / "datasets/synthetic")
    profiles = {name: sorted(len(cycle) for cycle, _ in entry["attractors"])
                for name, entry in witnesses.items()}
    (DEST / "cycle_profiles.json").write_text(json.dumps(profiles, indent=2) + "\n")
