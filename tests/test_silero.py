import torch
import torchaudio

model_file = '/data/data/com.termux/files/home/models/silero/v4_ru.pt'
model = torch.package.PackageImporter(model_file).load_pickle("tts_models", "model")

text = "??????! ? ??????! ? ?????? ????? ??????????? ? ?????."

print("Generating audio...")
audio = model.apply_tts(text=text, speaker='xenia', sample_rate=48000)
wav_path = '/data/data/com.termux/files/home/test_silero.wav'
torchaudio.save(wav_path, audio.unsqueeze(0), 48000)
print("Done!")
