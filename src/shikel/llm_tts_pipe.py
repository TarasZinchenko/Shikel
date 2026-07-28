import subprocess
import os

llama_path = "/data/data/com.termux/files/home/llama.cpp/build_vulkan/bin/llama-cli"
model_path = "/data/data/com.termux/files/home/models/Llama-3.2-3B-Abliterated-Q4.gguf"
piper_path = "/data/data/com.termux/files/home/piper/piper"
voice_path = "/data/data/com.termux/files/home/models/ru_RU-irina-medium.onnx"
espeak_data = "/data/data/com.termux/files/usr/share/espeak-ng-data"
wav_out = "/data/data/com.termux/files/home/shikel_out"

prompt = "Назови свое имя. Коротко."

print("Loading LLM model on GPU/CPU...")
llama_cmd = [
    llama_path, 
    "-m", model_path, 
    "-p", prompt, 
    "-n", "64", 
    "--gpu-layers", "99",
    "--temp", "0.7",
    "--log-disable"
]

proc = subprocess.Popen(llama_cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

buffer = ""
chunk_id = 0
for char in iter(lambda: proc.stdout.read(1), ""):
    buffer += char
    # Split text into chunks whenever a sentence ends
    if char in [".", "!", "?", "\n"]:
        text_chunk = buffer.strip()
        # Clean up prompt echo in Llama output
        if prompt in text_chunk:
            text_chunk = text_chunk.replace(prompt, "").strip()
            
        if len(text_chunk) > 2:
            print(f"[{chunk_id}] Speaking: '{text_chunk}'")
            out_file = f"{wav_out}{chunk_id}.wav"
            piper_cmd = ["grun", piper_path, "-m", voice_path, "--espeak_data", espeak_data, "-f", out_file]
            
            # Generate Audio
            subprocess.run(piper_cmd, input=text_chunk, text=True, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            
            # Play immediately
            print(f"[{chunk_id}] Playing Audio...")
            subprocess.run(["termux-media-player", "play", out_file], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            
            chunk_id += 1
            buffer = ""
