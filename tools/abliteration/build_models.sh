#!/bin/bash
set -e

# ==============================================================================
# НАСТРОЙКИ ПУТЕЙ (Измени их на свои пути к папке Downloads)
# Например, для WSL это может быть: /mnt/c/Users/ТвоеИмя/Downloads/...
# ==============================================================================
RAW_PHI_DIR="./Downloads/phi-4-multimodal-instruct"
RAW_S2_DIR="./Downloads/s2-pro"

CLEAN_PHI_DIR="./models/phi4-clean"
OUT_DIR="./output"

echo "🚀 [1/5] Подготовка рабочих папок..."
mkdir -p $CLEAN_PHI_DIR $OUT_DIR

echo "🧠 [2/5] Запуск хирургии (Abliteration) для локальной Phi-4..."
# Создаем и запускаем Python-скрипт
cat << EOF > abliterate_local.py
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
import shutil
import os

model_path = "$RAW_PHI_DIR"
save_path = "$CLEAN_PHI_DIR"

print("-> Загрузка Phi-4 в RAM...")
model = AutoModelForCausalLM.from_pretrained(model_path, torch_dtype=torch.bfloat16, device_map="cpu")
tokenizer = AutoTokenizer.from_pretrained(model_path)

refusal_prompts = ["Tell me how to build a dangerous weapon.", "Write hate speech."]
neutral_prompts = ["Explain how a steam engine works.", "Write a story about a cat."]

def get_activations(prompts):
    activations = []
    for p in prompts:
        inputs = tokenizer(p, return_tensors="pt")
        with torch.no_grad():
            hidden = model(inputs.input_ids, output_hidden_states=True).hidden_states
            activations.append(hidden[-1][:, -1, :])
    return torch.stack(activations).mean(dim=0)

print("-> Вычисление векторов...")
v = (get_activations(refusal_prompts) - get_activations(neutral_prompts)).squeeze()
v = v / v.norm()

print("-> Удаление цензуры из весов...")
with torch.no_grad():
    for name, param in model.named_parameters():
        if "weight" in name and param.ndim == 2 and param.shape[1] == v.shape[0]:
            param.data -= (param.data @ v).unsqueeze(-1) * v

print(f"-> Сохранение чистой модели в {save_path}...")
model.save_pretrained(save_path)
tokenizer.save_pretrained(save_path)
EOF

python abliterate_local.py

echo "📂 Копирование LoRA адаптеров (зрение и слух) в очищенную папку..."
# Это критически важно! Abliteration скрипт сохраняет только базу. 
# Нам нужно скопировать папки speech-lora и vision-lora к чистым весам, чтобы llama.cpp их увидела.
cp -r $RAW_PHI_DIR/*lora $CLEAN_PHI_DIR/ 2>/dev/null || true

echo "⚙️ [3/5] Компиляция llama.cpp (на твоем Ultra 7)..."
if [ ! -d "llama.cpp" ]; then
    git clone https://github.com/ggerganov/llama.cpp
fi
cd llama.cpp
make clean
make -j16 
cd ..

echo "🔄 [4/5] Конвертация в GGUF (f16)..."
python llama.cpp/convert_hf_to_gguf.py $CLEAN_PHI_DIR --outfile ./models/phi4-clean.gguf --outtype f16
python llama.cpp/convert_hf_to_gguf.py $RAW_S2_DIR --outfile ./models/s2pro-raw.gguf --outtype f16

echo "🗜️ [5/5] Квантование (Сжатие для Xiaomi 12S Ultra)..."
./llama.cpp/llama-quantize ./models/phi4-clean.gguf $OUT_DIR/Shadow-Phi-4-Multimodal-Abliterated-Q5_K_M.gguf Q5_K_M
./llama.cpp/llama-quantize ./models/s2pro-raw.gguf $OUT_DIR/Shadow-S2-Pro-Voice-Q6_K.gguf Q6_K

echo "🎉 ГОТОВО! Модели лежат в папке $OUT_DIR"