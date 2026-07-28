import os
import sys
import time
import subprocess
import threading
from queue import Queue
import re
import codecs
import json
import urllib.request
import speech_recognition as sr

llama_path = '/data/data/com.termux/files/home/llama.cpp/build/bin/llama-server'
model_path = '/data/data/com.termux/files/home/models/gemma-4-e2b.gguf'

piper_path = '/data/data/com.termux/files/home/piper/piper'
voice_path = '/data/data/com.termux/files/home/piper/ru_RU-irina-medium.onnx'
espeak_data = '/data/data/com.termux/files/usr/share/espeak-ng-data'

is_speaking = False

chat_history = [{"role": "system", "content": "Твое имя Шикель. Отвечай коротко в 2-4 предложения. без эмоций в скобках. Никаких формальностей."}]

def clean_text(text):
    text = re.sub(r'<\|.*?\|>', '', text)
    clean = re.sub(r'[*#\"\'_\[\]()<>\/|\\-]', '', text).strip()
    return clean

def normalize_for_wake(text):
    return re.sub(r'[^а-яa-z0-9 ]+', ' ', text.lower()).strip()

def has_wake_word(text):
    normalized = normalize_for_wake(text)
    variants = [
        'тест', 'шик', 'шикель', 'шикел', 'шикелька', 'шек', 'шекель', 'шекел', 'шрек',
        'чика', 'shik', 'shikel', 'shekel', 'sheckel', 'shek', 'chic', 'sheek'
    ]
    return any(v in normalized for v in variants)

def strip_wake_word(text):
    cleaned = re.sub(
        r'\b(тест|шикелька|шикель|шикел|шекель|шекел|шек|шик|шрек|чика|shikel|shekel|sheckel|shek|shik|chic|sheek)\b',
        '',
        text,
        flags=re.IGNORECASE
    )
    return re.sub(r'\s+', ' ', cleaned).strip()

def llm_worker(user_prompt, text_queue):
    global chat_history
    chat_history.append({"role": "user", "content": user_prompt})

    req_data = json.dumps({
        "messages": chat_history,
        "n_predict": 128,
        "temperature": 0.7,
        "stream": True
    }).encode('utf-8')

    req = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions", data=req_data, headers={'Content-Type': 'application/json'})

    sentence_buf = ""
    full_reply = ""
    try:
        with urllib.request.urlopen(req) as response:
            for line in response:
                decoded_line = line.decode('utf-8').strip()
                if decoded_line.startswith("data: "):
                    json_str = decoded_line[6:]
                    if json_str == "[DONE]":
                        break
                    try:
                        chunk = json.loads(json_str)
                        if "choices" in chunk and len(chunk["choices"]) > 0:
                            delta = chunk["choices"][0].get("delta", {})
                            if "content" in delta:
                                token = delta["content"]
                                full_reply += token
                                sentence_buf += token
                                if any(x in token for x in ['.', '!', '?', '\n']):
                                    cleaned = clean_text(sentence_buf)
                                    if cleaned:
                                        print(cleaned, end=" ", flush=True)
                                        text_queue.put(cleaned)
                                    sentence_buf = ""
                    except Exception:
                        pass
    except Exception as e:
        print("[LLM Request Error]", e)

    if sentence_buf.strip():
        cleaned = clean_text(sentence_buf)
        if cleaned:
            print(cleaned, flush=True)
            text_queue.put(cleaned)

    text_queue.put(None)
    chat_history.append({"role": "assistant", "content": full_reply})

import torch
import torchaudio

# Global Silero Model
print("Loading Silero TTS model...")
model_file = '/data/data/com.termux/files/home/models/silero/v4_ru.pt'
silero_model = torch.package.PackageImporter(model_file).load_pickle("tts_models", "model")
silero_model.to(torch.device('cpu'))

def tts_worker(text_queue, audio_queue):
    idx = 0
    while True:
        text = text_queue.get()
        if text is None:
            audio_queue.put(None)
            break
        
        text = text.replace('\n', ' ').strip()
        if not text:
            continue

        wav = f'/data/data/com.termux/files/home/s_{idx}.wav'
        
        try:
            # Generate Audio
            audio = silero_model.apply_tts(text=text + '.', speaker='xenia', sample_rate=48000)
            torchaudio.save(wav, audio.unsqueeze(0), 48000)
        except Exception as e:
            print(f"TTS Error: {e}")
            import os
            os.system(f'termux-tts-speak "{text}"')
            continue

        import os
        if not os.path.exists(wav) or os.path.getsize(wav) < 100:
            os.system(f'termux-tts-speak "{text}"')
        else:
            audio_queue.put(wav)
            idx += 1

def play_worker(audio_queue):
    while True:
        wav = audio_queue.get()
        if wav is None:
            break
        if not os.path.exists(wav):
            continue
        subprocess.run(['termux-media-player', 'play', wav], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        while True:
            time.sleep(0.1)
            chk = subprocess.run(['termux-media-player', 'info'], capture_output=True, text=True).stdout
            if 'Playing' not in chk:
                break
        os.system(f'rm -f {wav}')

def run_pipeline(user_prompt):
    global is_speaking
    os.system('rm -f /data/data/com.termux/files/home/s_*.wav')
    text_queue = Queue()
    audio_queue = Queue()

    print(f"\n[You]: {user_prompt}\n[Shikel]: ", end="")
    is_speaking = True

    t_llm = threading.Thread(target=llm_worker, args=(user_prompt, text_queue))
    t_tts = threading.Thread(target=tts_worker, args=(text_queue, audio_queue))
    t_play = threading.Thread(target=play_worker, args=(audio_queue,))

    t_llm.start()
    t_tts.start()
    t_play.start()

    t_llm.join()
    t_tts.join()
    t_play.join()
    print('\n')
    is_speaking = False

listen_loop_counter = 0

def listen_loop():
    global is_speaking
    global listen_loop_counter
    r = sr.Recognizer()
    print('\n[ Microphone Audio Gateway Activated. Speak! ]')
    while True:
        if is_speaking:
            time.sleep(1)
            continue

        listen_loop_counter += 1
        aac_file = f'/data/data/com.termux/files/home/listen_{listen_loop_counter}.aac'
        wav_file = f'/data/data/com.termux/files/home/listen_{listen_loop_counter}.wav'

        print('[*] Listening... ', end="", flush=True)
        os.system('termux-microphone-record -q >/dev/null 2>&1')
        time.sleep(0.3)
        os.system(f'termux-microphone-record -l 5 -e aac -f {aac_file} >/dev/null 2>&1')
        
        for _ in range(10):
            if is_speaking:
                break
            time.sleep(0.55)
            
        if is_speaking:
            continue

        os.system(f'ffmpeg -y -i {aac_file} -ar 16000 -ac 1 {wav_file} 2>/dev/null')
        text = ''
        try:
            with sr.AudioFile(wav_file) as s:
                audio = r.record(s)
            text = r.recognize_google(audio, language='ru-RU').lower()
            print(f' Heard: "{text}"')
        except sr.UnknownValueError:
            print(' (silence)')
        except Exception as e:
            print(f' [STT Err] {e}')

        os.system(f'rm -f {aac_file} {wav_file}')

        if not text:
            continue
            
        if has_wake_word(text):
            query = strip_wake_word(text)
            if not query:
                print("[!] Wake word spoken, but no command attached. Triggering default hi.")
                run_pipeline("Что случилось?")
            else:
                print(f"[!] Processing command: {query}")
                run_pipeline(query)

if __name__ == '__main__':
    print("[!] Booting up Gemma model server... (Takes ~15 seconds on first run, then 0s for chat!)")
    os.system('pkill -f llama-server')
    
    srv_cmd = ['taskset', '-c', '4-7', llama_path, '-m', model_path, '-c', '2048', '--port', '8080']
    
    server_process = subprocess.Popen(srv_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    for i in range(30):
        try:
            req = urllib.request.urlopen("http://127.0.0.1:8080/health", timeout=1)
            if req.status == 200:
                print("\n[!] LLaMA Server is READY!")
                break
        except Exception:
            pass
        time.sleep(1)

    print("[!] Performing Test Ping...")
    run_pipeline("Система инициализирована. Скажи Привет.")
    listen_loop()