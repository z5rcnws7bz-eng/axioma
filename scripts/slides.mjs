import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const root = process.cwd();
const build = path.join(root, "manuscript/build/slides");
const folder = path.join(root, "manuscript/releases");
const skill = process.env.AXIOMA_SLIDES_SKILL;
const { finalizePresentation, makeSpeakerNotesParagraphs } = await import(pathToFileURL(
  path.join(skill, "container_tools/artifact_tool_utils.mjs")));
const p = Presentation.create({ slideSize: { width: 1280, height: 720 } });
const theme = { ink: "#202020", paper: "#FFFFFF", muted: "#494949" };
const font = "Times New Roman";
const invisible = { style: "solid", fill: "none", width: 0 };
await fs.mkdir(build, { recursive: true });

function text(slide, name, value, x, y, w, h, size, options = {}) {
  const box = slide.shapes.add({
    name, geometry: "textbox", position: { left: x, top: y, width: w, height: h },
    fill: "none", line: invisible,
  });
  box.text = value;
  box.text.style = { typeface: font, fontSize: size + "pt", color: theme.ink, ...options };
  return box;
}

function page(title, subtitle) {
  const slide = p.slides.add();
  slide.background.fill = theme.paper;
  text(slide, "Title", title, 68, 57, 1144, 61, 35, { bold: true });
  text(slide, "Subtitle", subtitle.replace(/\.$/, ""), 68, 128, 1144, 58, 19, { color: theme.muted });
  return slide;
}

function notes(slide, cues, sources) {
  slide.speakerNotes.text = makeSpeakerNotesParagraphs({ cues, sources });
}

function heading(slide, name, value, x, y, w) {
  text(slide, name, value, x, y, w, 45, 22, { bold: true });
}

function body(slide, name, value, x, y, w, h = 150) {
  text(slide, name, value, x, y, w, h, 23);
}

async function plot(slide, stem, alt, pos) {
  const bytes = await fs.readFile(path.join(root, "figures", stem + ".png"));
  slide.images.add({ blob: bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
                     contentType: "image/png", alt, fit: "contain", position: pos });
}

{
  const s = p.slides.add();
  s.background.fill = theme.paper;
  text(s, "Title", "Identifiability from Partition Information\nin Finite Boolean Dynamical Systems",
       84, 146, 1112, 174, 42, { bold: true });
  text(s, "Author", "Jace E. Roman", 84, 405, 740, 54, 25);
  text(s, "Affiliation", "AXIOMA · qevora.research\nIndependent undergraduate researcher, Temple University",
       84, 471, 1030, 88, 17, { color: theme.muted });
  notes(s, ["Introduce the inverse problem: whether a complete list of cut values determines the network."],
        ["AXIOMA, Independent Mathematical Research Manuscript, version 0.2."]);
}
{
  const s = page("What does a labeled partition measure?", "The input X is uniform, and the deterministic network produces Y = F(X).");
  heading(s, "Source cut", "Complementary coordinate sets A and B", 67, 229, 990);
  body(s, "Signatures", "S₁   Information between the two output blocks\n\nS₂   Information from input A to output B\n\nS₃   The same directed comparison given input B", 68, 303, 1140, 315);
  notes(s, ["Emphasize that direction matters for the second and third comparisons.",
            "A reversible network always has a uniform output under uniform input."],
        ["AXIOMA manuscript, Sections 4–6."]);
}
const exactCensus = JSON.parse(await fs.readFile(path.join(root, "figures/census.json"), "utf8"));
const cycles = JSON.parse(await fs.readFile(path.join(root, "figures/cycle_profiles.json"), "utf8"));

{
  const s = page("Equal partition information, different wiring",
                 "At lag one, all three signatures agree on every labeled cut");
  await plot(s, "interaction_slide",
             "F and G use coordinates a, b and c. The dashed edge from a to c appears only in G.", {
    left: 134, top: 193, width: 1012, height: 370,
  });
  await plot(s, "witness_equations",
             "F(a,b,c) equals (a,a xor c,b). G(a,b,c) equals (a,a xor c,a xor b).", {
    left: 134, top: 568, width: 1012, height: 59,
  });
  text(s, "Edge caption", "The dashed arc from a to c appears only in G.", 134, 636, 1012, 42, 20,
       { alignment: "center" });
  notes(s, ["F(a,b,c) = (a, a ⊕ c, b). G(a,b,c) = (a, a ⊕ c, a ⊕ b).",
            "Invertibility gives zero S1. S2 and S3 come from binary submatrix ranks.",
            "The dashed arc from a to c is present only in G. The graphs have four and five arcs."],
        ["AXIOMA manuscript, Theorem 9.2 and the interaction figure."]);
}
{
  const s = page("A second step separates the reversible pair",
                 "The directed conditional signature agrees at lag one");
  await plot(s, "lag_signatures_slide",
             "S3 in bits for F and G, grouped by lag. F has one bit at lag two on source sets {a}, {a,b} and {a,c}. G has zero on each cut.", {
    left: 98, top: 190, width: 1084, height: 388,
  });
  for (const [name, x] of [["F", 112], ["G", 660]]) {
    const line = text(s, "Cycle lengths " + name, name + " cycle lengths  (" + cycles[name].join(", ") + ")",
                      x, 613, 508, 48, 22, { alignment: "center" });
    line.text.get(name).italic = true;
  }
  notes(s, ["The heatmap shows conditional mutual information I(X_A;Y_B | X_B), measured in bits. Y is the lag-k output.",
            "Source-side sets follow the ascending masks a, b, a and b, c, a and c, b and c.",
            "G squared is the identity. At lag two F retains a nonzero cut value for each source set containing a."],
        ["AXIOMA manuscript, Theorem 9.2 and the temporal signature figure."]);
}
{
  const s = page("The exact census", "A signature class contains maps with the same combined partition signature");
  const counts = new Intl.NumberFormat("en-US");
  const values = [["n", "Exhaustive domain", "Maps", "Signature classes"],
    ...exactCensus.rows.filter(row => row.exhaustive).map(row =>
      [String(row.n), row.domain, counts.format(row.maps), counts.format(row.signature_classes)])];
  const left = 96, top = 215, width = 1088, height = 290, rowHeight = height / values.length;
  const table = s.tables.add({ rows: values.length, columns: values[0].length,
    left, top, width, height, columnWidths: [90, 498, 194, 306], values });
  table.styleOptions = { headerRow: false, bandedRows: false, bandedColumns: false };
  table.borders.assign(invisible);
  for (let r = 0; r < values.length; r++) {
    table.rows[r].height = rowHeight;
    for (let c = 0; c < values[r].length; c++) {
      const cell = table.getCell(r, c);
      cell.fill = "#FFFFFF";
      cell.text.style = { typeface: font, fontSize: "23pt", color: theme.ink, bold: r === 0,
                          italic: r === 0 && c === 0, alignment: c === 1 ? "left" : "right" };
    }
  }
  for (const [name, y, weight, fill] of [
    ["Top rule", top, 1.5, "#5B5B5B"], ["Header rule", top + rowHeight, 0.75, "#9A9A9A"],
    ["Bottom rule", top + height, 1.5, "#5B5B5B"],
  ]) {
    s.shapes.add({ name, geometry: "rect", position: { left, top: y, width, height: weight },
                   line: invisible, fill });
  }
  text(s, "Census caption", exactCensus.caption, 96, 559, 1088, 74, 22);
  notes(s, ["The affine and reversible domains overlap. The table lists separate enumerations.",
            "The unrestricted three-variable pilot is excluded because it is a lexicographic prefix."],
        ["AXIOMA manuscript, Table 3 and the archived exact census."]);
}
{
  const s = page("All-lag ambiguity under strong connectivity",
                 "Two different obstructions in connected reversible networks");
  heading(s, "Graph obstruction", "Different graphs", 67, 220, 520);
  body(s, "Graph example",
       "The three-bit pair P, Q has period three and matching signatures at every lag. Its graphs have nine and eight arcs.", 67, 284, 500, 172);
  heading(s, "Dynamical obstruction", "Different cycle types", 650, 220, 550);
  body(s, "Cycle example",
       "The four-bit antipodal pair has period two and matching signatures at every lag. Both graphs are complete. The maps have 14 and 2 fixed points.", 650, 284, 525, 187);
  text(s, "Scope of product construction",
       "The product extensions giving both differences at once have disconnected graphs.", 67, 505, 1140, 48, 19);
  text(s, "Open mathematical question",
       "Can a strongly connected reversible pair differ in both graph and cycle type while agreeing at every lag?",
       67, 583, 1140, 72, 19);
  notes(s, ["The period-three graph ambiguity and the period-two cycle ambiguity concern different pairs.",
            "The product extensions preserve all-lag equality while adding isolated coordinates, so strong connectivity does not carry over.",
            "Full-context edge recovery uses n² CMI oracle values. Direct evaluation of each averages over 2^(n−1) contexts. One full table may be reused."],
        ["AXIOMA manuscript, Theorems 9.4–9.5 and Section 11.3."]);
}

for (let i = 0; i < p.slides.items.length; i++) {
  const png = await p.export({ slide:p.slides.items[i],format:"png",scale:1 });
  await fs.writeFile(path.join(build, "slide-" + (i+1) + ".png"), new Uint8Array(await png.arrayBuffer()));
}
const candidate = path.join(build,"candidate.pptx");
await (await PresentationFile.exportPptx(p)).save(candidate);
const target = process.env.AXIOMA_PPTX_DEST || path.join(folder,"AXIOMA_Academic_Presentation.pptx");
const receipt = await finalizePresentation({
  workspaceDir:root, candidatePath:candidate, finalPath:target,
  pythonExecutable:process.env.AXIOMA_RUNTIME_PYTHON,
  integrityValidatorPath:path.join(skill,"container_tools/inspect_presentation_package_integrity.py"),
  layoutValidatorPath:path.join(skill,"container_tools/inspect_presentation_layout_geometry.py"),
  layoutArgs:["--expected-slide-size-emu","12192000,6858000","--require-native-table-slide","5"],
  explicitTotalSlideCount:6, requiredNativeTableOwnerSlides:[5],
  fontPolicy:{basis:"design",families:[font]}, verifyArtifactToolImport:true,
  receiptPath:path.join(await fs.mkdtemp(path.join(build,"receipt-")),"validation.json"),
});
console.log(receipt);
