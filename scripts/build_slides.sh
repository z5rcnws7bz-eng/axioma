#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
AXIOMA_RUNTIME_ROOT=$(printenv AXIOMA_RUNTIME_ROOT || printf '%s' "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies")
export RUNTIME_NODE_MODULES="$AXIOMA_RUNTIME_ROOT/node/node_modules"
export AXIOMA_RUNTIME_PYTHON="$AXIOMA_RUNTIME_ROOT/python/bin/python"
export AXIOMA_SLIDES_SKILL="$(printenv AXIOMA_SLIDES_SKILL || printf '%s' "$HOME/.codex/plugins/cache/openai-primary-runtime/presentations/26.1209.12334/skills/presentations")"
mkdir -p manuscript/build/slides manuscript/build/release-stage manuscript/releases
ln -sfn "$RUNTIME_NODE_MODULES" manuscript/build/slides/node_modules
cp scripts/slides.mjs manuscript/build/slides/build.mjs
AXIOMA_STAGE="$(mktemp -d "$PWD/manuscript/build/release-stage/deck-XXXXXX")"
export AXIOMA_PPTX_DEST="$AXIOMA_STAGE/AXIOMA_Academic_Presentation.pptx"
"$AXIOMA_RUNTIME_ROOT/node/bin/node" --check manuscript/build/slides/build.mjs
"$AXIOMA_RUNTIME_ROOT/node/bin/node" manuscript/build/slides/build.mjs
cp "$AXIOMA_PPTX_DEST" manuscript/releases/AXIOMA_Academic_Presentation.pptx
