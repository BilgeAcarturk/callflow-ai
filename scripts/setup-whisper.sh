
#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MODEL_DIR="$PROJECT_ROOT/tools/models"
MODEL_FILE="$MODEL_DIR/ggml-base.bin"

if [[ "$(uname -s)" != "Darwin" ]]; then
    echo "This setup script currently supports macOS."
    exit 1
fi

if ! command -v brew >/dev/null 2>&1; then
    echo "Homebrew is required: https://brew.sh"
    exit 1
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
    brew install ffmpeg
fi

if ! command -v whisper-cli >/dev/null 2>&1; then
    brew install whisper.cpp
fi

mkdir -p "$MODEL_DIR"

if [[ ! -s "$MODEL_FILE" ]]; then
    curl -fL --retry 3 \
        -o "$MODEL_FILE.part" \
        "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin"

    mv "$MODEL_FILE.part" "$MODEL_FILE"
fi

echo "Whisper setup complete."
echo "Model: $MODEL_FILE"
