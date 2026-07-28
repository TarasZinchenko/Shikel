#!/data/data/com.termux/files/usr/bin/bash

MODEL_URL="https://huggingface.co/rhasspy/piper-voices/resolve/main/ru/ru_RU/irina/medium/ru_RU-irina-medium.onnx"
JSON_URL="https://huggingface.co/rhasspy/piper-voices/resolve/main/ru/ru_RU/irina/medium/ru_RU-irina-medium.onnx.json"
MODEL_DIR="$HOME/models"
MODEL_FILE="$MODEL_DIR/ru_RU-irina-medium.onnx"
OUTPUT_WAV="$HOME/shikel_speaking.wav"

mkdir -p "$MODEL_DIR"

if [ ! -f "$MODEL_FILE" ]; then
    echo "Downloading Irina Voice Model..."
    curl -sL "$MODEL_URL" -o "$MODEL_FILE"
    curl -sL "$JSON_URL" -o "${MODEL_FILE}.json"
fi

if ! command -v piper &> /dev/null; then
    echo "[!] Native piper not in PATH. Assuming we need to use glibc-runner or Python pipeline"
    # To bypass Android bionic libc.so.6 issues with precompiled linux piper:
    if ! command -v grun &> /dev/null; then
        pkg in glibc-runner -y &> /dev/null
    fi
fi

echo "Привет. Я Шикель. Сейчас тестируется мой настоящий голос через Piper, а не встроенный в телефон синтезатор." | grun ~/piper/piper -m "$MODEL_FILE" -f "$OUTPUT_WAV"

if [ -f "$OUTPUT_WAV" ]; then
    echo "Playing generated audio natively..."
    termux-media-player play "$OUTPUT_WAV"
else
    echo "[x] Piper failed to generate audio. Fallback required."
fi
