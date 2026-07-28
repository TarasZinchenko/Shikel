import subprocess
import sys
import re
import time
import threading
import queue
import os
import torch
import torchaudio

llama_path = '/data/data/com.termux/files/home/llama.cpp/build_vulkan/bin/llama-cli'
model_path = '/data/data/com.termux/files/home/models/Llama-3.2-3B-Abliterated-Q4.gguf'

print("Loading Silero TTS v5.4...")
model_file = '/data/data/com.termux/files/home/models/silero/v5_4_ru.pt'
silero_model = torch.package.PackageImporter(model_file).load_pickle('tts_models', 'model')
silero_model.to(torch.device('cpu'))

prompt = '<|begin_of_text|><|start_header_id|>system<|end_header_id|>\nТвое имя Шикель. Отвечай развернуто и подробно, как энциклопедист без эмоций в скобках и спецсимволов. Используй только текст для произношения Ириной.<|eot_id|><|start_header_id|>user<|end_header_id|>\nРасскажи мне очень много интересных фактов про сов. Как они охотятся, почему могут так сильно поворачивать голову, какие бывают их виды.<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n'

cmd = ['taskset', '-c', '4-7', llama_path, '-m', model_path, '-p', prompt, '-n', '-1', '--temp', '0.7', '--log-disable', '--no-display-prompt', '--no-cnv']

sentence_queue = queue.Queue(maxsize=100)
audio_queue = queue.Queue(maxsize=100)

def llm_thread():
    print("Starting LLM process...")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
    buf = ''
    started = False
    
    # Read chunk by char
    for char in iter(lambda: proc.stdout.read(1), ''):
        if not char: break
        
        # Wait for the magic token that starts the assistant response
        if not started:
            buf += char
            # Keep buffer size manageable
            if len(buf) > 2000:
                buf = buf[-2000:]
            
            if 'assistant<|end_header_id|>' in buf:
                started = True
                # Strip everything before the response
                buf = buf.split('assistant<|end_header_id|>')[-1].strip()
                if buf.startswith('\n'):
                    buf = buf[1:]
                if buf.startswith('>'):
                    buf = buf[1:].strip()
            continue
            
        buf += char
        # Check if punctuation is reached and buffer is large enough for v5.4
        if char in '.!?\n':
            s = buf.replace('\n', ' ').strip()
            clean = re.sub(r'[*#\"\'_\[\]()<>|▄█▀]', '', s).strip()
            if len(clean) > 40 or char == '\n':
                if len(clean) > 3 and 'llama' not in clean.lower() and 'build:' not in clean.lower():
                    print(f"Gen >> {clean}", flush=True)
                    sentence_queue.put(clean)
                buf = ''
            
    # Cleanup after completion
    if buf.strip() and started:
        clean = re.sub(r'[*#\"\'_\[\]()<>|▄█▀]', '', buf.strip()).strip()
        if len(clean) > 3:
            sentence_queue.put(clean)
            
    sentence_queue.put(None)
    print("LLM thread finished.", flush=True)

def tts_thread():
    idx = 0
    while True:
        text = sentence_queue.get()
        if text is None:
            audio_queue.put(None)
            print("TTS thread finished.", flush=True)
            break
            
        wav = f'/data/data/com.termux/files/home/stream_{idx}.wav'
        idx += 1
        
        # Silero V5.4 synthesis
        try:
            audio = silero_model.apply_tts(text=text + '.', speaker='baya', sample_rate=48000)
            torchaudio.save(wav, audio.unsqueeze(0), 48000)
        except Exception as e:
            print(f"TTS Err: {e}")
            os.system(f'termux-tts-speak "{text}"')
            
        # Give Android 100ms to register
        time.sleep(0.1)
        
        # Poll playback status
        while True:
            chk = subprocess.run(['termux-media-player', 'info'], capture_output=True, text=True).stdout
            if 'Playing' not in chk:
                break
            time.sleep(0.1)

if __name__ == '__main__':
    # Cleanup explicitly
    os.system('rm -f /data/data/com.termux/files/home/stream_*.wav')
    os.system('termux-media-player stop >/dev/null 2>&1')
    
    t1 = threading.Thread(target=llm_thread)
    t2 = threading.Thread(target=tts_thread)
    t3 = threading.Thread(target=play_thread)
    
    t1.start()
    t2.start()
    t3.start()
    
    t1.join()
    t2.join()
    t3.join()
    print("Finished speaking everything seamlessly.", flush=True)
