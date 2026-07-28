# Shikel Assistant

Shikel Assistant is a lightweight, low-latency, fully offline voice assistant engine designed for Android devices running inside a Termux environment. The system orchestrates Speech-to-Text (STT), local LLM inference via `llama.cpp`, and neural Text-to-Speech (TTS) via Silero or Piper into a continuous, real-time streaming pipeline.

Additionally, this repository includes tooling for model un-censoring (refusal vector abliteration), GGUF conversion, quantization, and automated SSH deployment to mobile hardware.

---

## Technical Architecture

```
[ Microphone Input ]
         │
         ▼
[ Termux Audio Recorder ] ──> [ FFmpeg 16kHz PCM ]
                                       │
                                       ▼
                              [ Speech Recognition ]
                                       │ (Wake Word Filter)
                                       ▼
                            [ llama-server (GGUF) ]
                                       │ (SSE Token Stream)
                                       ▼
                             [ Sentence Aggregator ]
                                       │
                                       ▼
                              [ Silero / Piper TTS ]
                                       │
                                       ▼
                           [ termux-media-player ]
```

The pipeline operates on a multi-threaded streaming model:
1. **Audio Capture Gateway**: Captures microphone input via Termux APIs, converts audio to 16kHz mono WAV using FFmpeg, and transcribes audio via SpeechRecognition.
2. **Wake Word Filter**: Filters incoming text against wake-word variants (`"Шикель"`, `"Shikel"`, etc.) before forwarding the query.
3. **Local LLM Engine**: Interfaces with `llama-server` (running quantized GGUF models like Gemma or Llama 3.2 on local CPU/Vulkan acceleration) over localhost HTTP Server-Sent Events (SSE).
4. **Streaming TTS**: Aggregates streamed text chunks into complete sentences and synthesizes speech in real time using Silero PyTorch or Piper ONNX models.
5. **Non-blocking Audio Output**: Queues generated WAV segments for asynchronous playback via `termux-media-player`, preventing audio stutter or pipeline blocking.

---

## Directory Structure

```
Shikel/
├── src/
│   └── shikel/
│       ├── __init__.py         # Package initialization
│       ├── core.py             # Main assistant runtime loop & wake-word engine
│       ├── llm_client.py       # Streaming client for llama-server
│       └── llm_tts_pipe.py     # Pipelined LLM-to-TTS streaming benchmark
├── tools/
│   ├── abliteration/
│   │   ├── abliterate.py       # Model refusal vector extraction & removal
│   │   ├── build_models.sh     # End-to-end model conversion & quantization script
│   │   ├── fix_nl.py           # Text formatting & newline cleanup helper
│   │   └── oom_fix.py          # Memory optimization & cache management
│   ├── deployment/
│   │   ├── deploy_termux.py    # Automated SSH deployment script for Android/Termux
│   │   └── install_xapk.py     # Android XAPK split installer utility
│   └── silero/
│       ├── download_silero.py  # Downloader for Silero TTS weights
│       └── silero_utils.py     # Silero PyTorch helper utilities
├── tests/
│   ├── bench_pipeline.py       # Threaded pipeline latency test
│   ├── piper_test.ps1          # PowerShell benchmark for Piper TTS
│   ├── test_audio.py           # Termux audio gateway diagnostic test
│   ├── test_piper.sh           # Shell benchmark for native Piper execution
│   └── test_silero.py          # Silero TTS standalone execution test
├── archive/                    # Archived legacy implementations and backups
├── docs/                       # Project documentation
├── .gitignore                  # Git ignore rules
└── README.md                   # Project documentation
```

---

## Requirements and Prerequisites

### Target Device (Android / Termux)
- Termux terminal app installed via F-Droid (not Google Play).
- Termux API package (`pkg install termux-api`).
- Dependencies: `ffmpeg`, `python3`, `espeak-ng`, `sshd`, `llama.cpp` binary compiled with ARM NEON / Vulkan flags.
- Python packages: `torch`, `torchaudio`, `speechrecognition`, `requests`.

### Host Workstation (Model Preparation & Deployment)
- Linux or WSL2 (Windows Subsystem for Linux) with Python 3.10+.
- PyTorch and Hugging Face `transformers` library.
- OpenSSH client for automated deployment.

---

## Model Preparation & Abliteration Workflow

To strip refusal vectors (censorship/safety filters) from open-weight models (e.g. Phi-4, Llama 3.2) and prepare quantized GGUF weights for mobile deployment:

1. **Refusal Vector Orthogonalization**:
   Run the abliteration script to calculate refusal vectors from contrastive prompt pairs and subtract their projections from model weights:
   ```bash
   python tools/abliteration/abliterate.py
   ```

2. **Automated Conversion and Quantization**:
   Execute the build script to compile `llama.cpp`, convert Hugging Face weights to GGUF format, and generate quantized binaries tailored for mobile CPUs (e.g. Q5_K_M or Q6_K):
   ```bash
   bash tools/abliteration/build_models.sh
   ```

Outputs will be saved in `./output/` ready for mobile transfer.

---

## Remote Deployment to Android

Ensure Termux is running on your mobile device with `sshd` active on port 8022.

Execute the deployment script on your workstation:
```bash
python tools/deployment/deploy_termux.py
```

The deployment script performs the following steps:
- Transfers core assistant runtime to the remote device home directory.
- Terminates existing stale background processes (`python`, `termux-microphone-record`, `ffmpeg`).
- Enables Termux wake lock (`termux-wake-lock`) to maintain CPU active state.
- Spawns the voice assistant in detached background mode (`nohup python -u ~/shikel_assistant.py`).

---

## Running the Voice Assistant

To start the assistant directly inside Termux:

```bash
python src/shikel/core.py
```

### Process Lifecycle:
1. Spawns `llama-server` on CPU cores 4-7 with target context window size `c=2048` on port `8080`.
2. Polls `http://127.0.0.1:8080/health` until server initialization completes (~15 seconds on cold boot).
3. Pre-loads the Silero TTS neural model into CPU memory.
4. Executes initialization verification ping and enters the interactive microphone listening loop.

---

## Configuration Reference

Key variables can be adjusted inside `src/shikel/core.py`:

| Parameter | Default Value | Description |
|---|---|---|
| `llama_path` | `~/llama.cpp/build/bin/llama-server` | Path to llama.cpp server binary |
| `model_path` | `~/models/gemma-4-e2b.gguf` | Path to quantized LLM GGUF file |
| `model_file` | `~/models/silero/v4_ru.pt` | Path to Silero TTS PyTorch model package |
| `wake_words` | `["шикель", "shikel", ...]` | Recognized wake-word trigger list |
| `temperature` | `0.7` | LLM generation sampling temperature |
| `n_predict` | `128` | Maximum tokens per response chunk |

---

## License

This project is distributed under the MIT License.
