import subprocess
import sys
import re

llama_path = '/data/data/com.termux/files/home/llama.cpp/build_vulkan/bin/llama-cli'
model_path = '/data/data/com.termux/files/home/models/Llama-3.2-3B-Abliterated-Q4.gguf'

prompt = 'Ты мудрая сова. Скажи мне, почему ты можешь так сильно поворачивать голову?'

cmd = [
    'taskset', '-c', '4-7', 
    llama_path, 
    '-m', model_path, 
    '-p', prompt, 
    '-n', '64', 
    '--temp', '0.7', 
    '--log-disable',
    '--no-display-prompt'
]

print("Starting pure text gen...")
proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

for char in iter(lambda: proc.stdout.read(1), ''):
    sys.stdout.write(char)
    sys.stdout.flush()
