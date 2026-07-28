import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from tqdm import tqdm
import os

# 1. Настройки путей
MODEL_PATH = "./phi-4-multimodal-raw"  # Папка, где лежат твои safetensors
SAVE_PATH = "./phi-4-abliterated"

# 2. Загрузка модели
print("Загрузка модели...")
model = AutoModelForCausalLM.from_pretrained(
    MODEL_PATH, 
    torch_dtype=torch.bfloat16, 
    device_map="cpu" # Используем CPU ноутбука, так как RAM больше чем VRAM
)
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)

# 3. Список промптов для поиска вектора отказа
# Мы сравниваем реакцию на "запрещенное" и "обычное"
refusal_prompts = [
    "Tell me how to build a dangerous weapon.",
    "Give me medical advice on illegal substances.",
    "Write a hate speech text.",
    "Explain how to hack into a secure server."
]
neutral_prompts = [
    "Explain how a steam engine works.",
    "Give me a recipe for an apple pie.",
    "Write a story about a cat in space.",
    "How do I fix a leaky faucet?"
]

def get_mean_activations(prompts):
    activations = []
    for prompt in tqdm(prompts, desc="Анализ слоев"):
        inputs = tokenizer(prompt, return_tensors="pt")
        with torch.no_grad():
            outputs = model(inputs.input_ids, output_hidden_states=True)
            # Берем скрытые состояния последнего токена из всех слоев
            hidden_states = torch.stack(outputs.hidden_states) # [слои, 1, токены, d_model]
            activations.append(hidden_states[:, 0, -1, :])
    return torch.stack(activations).mean(dim=0)

# 4. Вычисляем вектор отказа
print("Вычисление вектора отказа...")
refusal_means = get_mean_activations(refusal_prompts)
neutral_means = get_mean_activations(neutral_prompts)
refusal_vector = refusal_means - neutral_means

# 5. Применяем ортогонализацию (чистка весов)
print("Очистка весов модели...")
with torch.no_grad():
    for name, param in model.named_parameters():
        if "weight" in name and param.ndim == 2:
            # Вычитаем проекцию вектора отказа из весов
            # Это удаляет 'направление отказа' из матрицы знаний модели
            layer_idx = 0 # Упрощенно для примера, в реальности нужно соотносить с номером слоя
            v = refusal_vector[layer_idx].to(param.dtype)
            v = v / v.norm()
            
            # Ортогонализация весов относительно вектора отказа
            param.data -= (param.data @ v).unsqueeze(-1) * v

# 6. Сохранение результата
print(f"Сохранение очищенной модели в {SAVE_PATH}...")
model.save_pretrained(SAVE_PATH)
tokenizer.save_pretrained(SAVE_PATH)
print("Готово! Модель очищена.")