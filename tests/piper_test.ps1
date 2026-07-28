$ErrorActionPreference = "Stop"
Write-Host "Running Check..."
$res = ssh -o BatchMode=yes -p 8022 u0_a3@100.73.111.25 "echo ONLINE_PROBE"
Write-Host "SSH Result: $res"
$runPiper = ssh -o BatchMode=yes -p 8022 u0_a3@100.73.111.25 "cd ~/models && ls -al && ~/piper/piper --model /data/data/com.termux/files/home/models/ru_RU-irina-medium.onnx --output_file /data/data/com.termux/files/home/hello.wav --text `"Привет я Шикель`"" 2>&1
Write-Host "Piper Output: $runPiper"
$play = ssh -o BatchMode=yes -p 8022 u0_a3@100.73.111.25 "termux-media-player play /data/data/com.termux/files/home/hello.wav" 2>&1
Write-Host "Player Output: $play"
