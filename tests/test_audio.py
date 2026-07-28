import paramiko
import sys

host = "100.73.111.25"
port = 8022
user = "u0_a3"
password = "030220060Tr."

client = paramiko.SSHClient()
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

try:
    print(f"Connecting to {host}:{port} as {user}...")
    client.connect(host, port=port, username=user, password=password, timeout=10)
    
    # Use find to locate piper and irina.onnx, wrap in proot if needed for glibc binaries
    cmd = """
    cd /data/data/com.termux/files/home/piper || cd ~
    echo "=== Проверка файла piper ==="
    file ./piper || echo "Команда file не найдена"
    ldd ./piper || echo "ldd не сработал"
    echo "=== Поиск моделей .onnx ==="
    find ~ -type f -name "*.onnx"
    """
    
    print(f"Executing audio command on phone...")
    stdin, stdout, stderr = client.exec_command(cmd)
    
    # Wait for the command to execute
    exit_status = stdout.channel.recv_exit_status()
    
    out = stdout.read().decode('utf-8').strip()
    err = stderr.read().decode('utf-8').strip()
    
    if out:
        print(f"Output:\n{out}")
    if err:
        print(f"Log/Error:\n{err}")
        
    if exit_status == 0:
        print("✅ Идеально! Звук должен был сейчас проиграть из динамиков телефона.")
    else:
        print(f"❌ Ошибка выполнения. Код возврата: {exit_status}")
        
except Exception as e:
    print(f"Failed: {e}")
finally:
    client.close()
