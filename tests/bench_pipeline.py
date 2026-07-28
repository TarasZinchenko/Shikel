import subprocess
import sys
import re
import time
import os
import threading
from queue import Queue

llama_path = '/data/data/com.termux/files/home/llama.cpp/build_vulkan/bin/llama-cli'
model_path = '/data/data/com.termux/files/home/models/Llama-3.2-3B-Abliterated-Q4.gguf'
piper_path = '/data/data/com.termux/files/home/piper/piper'
voice_path = '/data/data/com.termux/files/home/models/ru_RU-irina-medium.onnx'
espeak_data = '/data/data/com.termux/files/usr/share/espeak-ng-data'

prompt = '''<|begin_of_text|><|start_header_id|>system<|end_header_id|>
Твое имя Шикель. Отвечай как энциклопедист без эмоций в скобках. Используй только текст для произношения.<|eot_id|><|start_header_id|>user<|end_header_id|>
Расскажи мне очень много интересных фактов про сов. Как они охотятся, почему могут так сильно поворачивать голову, какие бывают их виды. Говори как можно дольше.<|eot_id|><|start_header_id|>assistant<|end_header_id|>
'''

print('Starting Pipelined LLM Generation...')

# Queues for threading
text_queue = Queue()   # LLM -> Piper
audio_queue = Queue()  # Piper -> Player

os.system('rm -f /data/data/com.termux/files/home/s_*.wav')

def clean_text(text):
    text = re.sub(r'<\|.*?\|>', '', text)  # strips Llama 3 tags like <|eot_id|> if any leak out
    clean = re.sub(r'[*#\"\'_\[\]()<>▄█▀|]', '', text).strip()
    return clean

def llm_worker():
    # Adding --no-display-prompt to hide prompt from stdout
    cmd = ['taskset', '-c', '4-7', llama_path, '-m', model_path, '-p', prompt, '-n', '512', 
           '--temp', '0.7', '--log-disable', '--no-display-prompt']
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
    
    buf = ''
    
    for char in iter(lambda: proc.stdout.read(1), ''):
        sys.stdout.write(char) # Echo everything directly to debug
        sys.stdout.flush()
        buf += char
        
        # Punctuation check to chunk TTS
        if char in '.!?\n':
            s = clean_text(buf)
            # Filter out any lingering prompt text
            if 'Твое имя Шикель' in s or 'Как они охотятся' in s or 'assistant' in s:
                buf = ''
                continue
                
            if len(s) > 2 and not ('доступные команды' in s.lower() or 'llama.cpp' in s.lower() or 'generation prompt' in s.lower() or '/exit' in s.lower()):
                print(f" LLM -> TTS: {s}")
                text_queue.put(s)
            buf = ''
            
    # Send leftovers
    s = clean_text(buf)
    if len(s) > 2:
        text_queue.put(s)
    text_queue.put(None) # Signal LLM is done

def tts_worker():
    idx = 0
    while True:
        text = text_queue.get()
        if text is None:
            audio_queue.put(None) # Signal TTS is done
            break
            
        wav = f'/data/data/com.termux/files/home/s_{idx}.wav'
        # Generate Audio
        subprocess.run(['grun', piper_path, '-m', voice_path, '--espeak_data', espeak_data, '-f', wav], input=text + '.', text=True, stderr=subprocess.DEVNULL)
        
        audio_queue.put(wav)
        idx += 1

def play_worker():
    while True:
        wav = audio_queue.get()
        if wav is None:
            break
            
        # Play asynchronously via termux-media-player
        subprocess.run(['termux-media-player', 'play', wav], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        
        # Block this thread until playing finishes
        while True:
            time.sleep(0.1)
            chk = subprocess.run(['termux-media-player', 'info'], capture_output=True, text=True).stdout
            if 'Playing' not in chk:
                break
        
        # Prevent disk filling up (optional)
        # os.system(f'rm -f {wav}')

# Start pipeline
t_llm = threading.Thread(target=llm_worker)
t_tts = threading.Thread(target=tts_worker)
t_play = threading.Thread(target=play_worker)

t_llm.start()
t_tts.start()
t_play.start()

t_llm.join()
t_tts.join()
t_play.join()
print("All finished!")
