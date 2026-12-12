# Environment audit

Initial workstation inspection and project-local dependency audit.

## Hardware

- **os** | 27.0
- **build** | 26A428
- **arch** | arm64
- **chip** | Apple M5
- **physical_bytes** | 17179869184
- **available_bytes** | 3229745152
- **memory_pressure** | The system has 17179869184 (1048576 pages with a page size of 16384).
System-wide memory free percentage: 37%
- **swap_used_bytes** | 6031343616
- **disk_available_bytes** | 340611252224

## Tools

- **Python (project)** | 3.12.16
- **Git** | git version 2.54.0 (Apple Git-157)
- **Ollama** | ollama version is 0.40.21
- **llama.cpp** | version: 1.1.0 (build 12774, commit 171527522)
- **Antigravity** | 1.5.30
- **Codex** | codex-cli 0.172.0
- **Lean** | Unavailable
- **Lake** | Unavailable
- **Mathlib** | Unavailable in project
- **SageMath** | Unavailable
- **LaTeX** | Unavailable
- **mlx** | Unavailable in project
- **mlx-lm** | Unavailable in project
- **sympy** | 1.14.0
- **z3-solver** | 5.5.0.0
- **networkx** | 3.7
- **numpy** | 2.5.5
- **scipy** | 1.18.1
- **ipykernel** | 7.4.0
- **nbclient** | 0.11.0
- **matplotlib** | 3.11.2

System Python was 3.14.7. Python 3.11.17 was also found in the Bonsai demo environment.
The project uses Python 3.12.16. System Jupyter was found; project notebooks use ipykernel and nbclient.

## Model inventory

- mimo-v2.6:9b-q4_K_M | cc58eacf0e3e4a96556657fe6f29c80ca38401bf242eec83f4eee074dd02bc86 | 6550811033 bytes
- ple-qwen-dev:latest | 97e9c18b47268c43a5ec0185b0d4b295d731b704fbc8783cef13756082909c32 | 2497293464 bytes
- qwen3:4b-instruct-2507-q4_K_M | 0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0 | 2497293803 bytes
- ple-qwen-smoke:latest | 4b82d451967333f4ad8a4e1000277ec1f41ba5702fd2e1adc0f7fcfd988856fc | 1359293086 bytes
- qwen3:1.7b | 8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7 | 1359293444 bytes
- qwen35-code:latest | c9dc62f8de7873932572492f36460f055867d9e8847bc6a5a2f4636f54af1ef3 | 7639230374 bytes
- qwen3.5:9b | d63f830f28d515fefea546f213fca7a75e9dd5176ef51a6deabc952d1c99a911 | 7639229431 bytes

Gemini IDs advertised by `agy models` | gemini-4-hydrogen-high, gemini-4-hydrogen-xhigh, gemini-4-hydrogen-medium, gemini-4-hydrogen-low

`agy --help` reports explicit model selection, noninteractive print, timeout, sandbox, and session settings.
`codex --help` reports noninteractive execution. The active Codex environment serves as director via manual packets.
Ollama API binds to the literal localhost endpoint in AXIOMA. External GGUF and MLX weights are pinned by SHA-256.
Live inference and quality results are recorded separately by the benchmark. Discovery alone establishes inventory.
Memory and disk availability are snapshots. Installed weights are outside the generated-results storage budget.
The three Ollama aliases share parameters with their canonical entries. Both Bonsai formats are one reviewer.
ESM2 is outside the mathematical reasoning allowlist.

## Project-local follow-up

The initial audit found Lean, Lake, and Mathlib unavailable on PATH. A project-local Lean 4.19.0 and its bundled Lake were subsequently installed from the Lean project release. The finite certificate imports Lean core. There is no Mathlib checkout in the project. Tectonic 0.14.1 was available as a local LaTeX compiler. Pandoc 3.14 was installed for the editable export. Reported Git/Python and runtime availability describe this workstation and project environment.
