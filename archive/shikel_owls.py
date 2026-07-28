import subprocess
import sys
import re
import time

llama_path = '/data/data/com.termux/files/home/llama.cpp/build_vulkan/bin/llama-cli'
model_path = '/data/data/com.termux/files/home/models/Llama-3.2-3B-Abliterated-Q4.gguf'
piper_path = '/data/data/com.termux/files/home/piper/piper'
voice_path = '/data/data/com.termux/files/home/models/ru_RU-irina-medium.onnx'
espeak_data = '/data/data/com.termux/files/usr/share/espeak-ng-data'

prompt = '<|begin_of_text|><|start_header_id|>system<|end_header_id|>\nТвое имя Шикель. Отвечай развернуто и подробно, как энциклопедист без эмоций в скобках и спецсимволов. Используй только текст для произношения Ириной.<|eot_id|><|start_header_id|>user<|end_header_id|>\nРасскажи мне очень много интересных фактов про сов. Как они охотятся, почему могут так сильно поворачивать голову, какие бывают их виды. Говори как можно дольше.<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n'

print('Starting LLM Pipeline to generate 512 tokens about owls...')
sys.stdout.flush()

cmd = ['taskset', '-c', '4-7', llama_path, '-m', model_path, '-p', prompt, '-n', '512', '--temp', '0.7', '--log-disable', '--no-display-prompt']
llama_proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)

buf = ''
idx = 0

def play_audio_sync(wav):
    # Wait to make sure media player takes it over
    subprocess.run(['termux-media-player', 'play', wav], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    while True:
        # Give Android 100ms to start
        time.sleep(0.1) 
        chk = subprocess.run(['termux-media-player', 'info'], capture_output=True, text=True).stdout
        if 'Playing' not in chk:
            break

def format_saying(text, idx):
    clean = re.sub(r'[*#\"\'_\[\]()<>▄█▀|]', '', text).strip()
    if len(clean) < 3 or 'llama.cpp' in clean.lower() or 'available commands' in clean.lower() or 'build:' in clean.lower(): return
    if 'prompt' in clean.lower() and 'generation' in clean.lower(): return
    print(f'Saying >> {clean}')
    sys.stdout.flush()
    
    wav = f'/data/data/com.termux/files/home/s_{idx}.wav'
    # Adding a period forces Piper to finish intonation smoothly
    subprocess.run(['grun', piper_path, '-m', voice_path, '--espeak_data', espeak_data, '-f', wav], input=clean + '.', text=True, stderr=subprocess.DEVNULL)
    play_audio_sync(wav)

for char in iter(lambda: llama_proc.stdout.read(1), ''):
    buf += char
    if char in '.!?\n':
        s = buf.strip()
        if 'assistantend_header_id' in s:
            s = s.split('assistantend_header_id')[-1].strip()
        if len(s) > 2:
            format_saying(s, idx)
            idx += 1
        buf = ''
