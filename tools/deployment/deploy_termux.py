import subprocess
import time

HOST = "u0_a3@100.73.111.25"
PORT = "8022"
SSH_BASE = [
    "ssh",
    "-p",
    PORT,
    "-o",
    "BatchMode=yes",
    "-o",
    "ConnectTimeout=8",
    "-o",
    "ServerAliveInterval=10",
    "-o",
    "ServerAliveCountMax=3",
    HOST,
]


def run_ssh(remote_cmd, check=True, input_text=None, retries=3):
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            return subprocess.run(
                SSH_BASE + [remote_cmd],
                input=input_text,
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=20,
                check=check,
            )
        except Exception as e:
            last_err = e
            if attempt < retries:
                print(f"SSH attempt {attempt}/{retries} failed, retrying...")
                time.sleep(1.5)
    raise last_err


import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
CORE_PATH = os.path.join(REPO_ROOT, "src", "shikel", "core.py")

print("Uploading to Android...")
try:
    with open(CORE_PATH, "r", encoding="utf-8") as f:
        code = f.read()

    run_ssh("cat > ~/shikel_assistant.py", input_text=code, retries=4)

    print("Killing existing python processes on phone...")
    run_ssh(
        "killall -9 python >/dev/null 2>&1; "
        "killall -9 termux-microphone-record >/dev/null 2>&1; "
        "killall -9 ffmpeg >/dev/null 2>&1; "
        "rm -f ~/listen*.aac ~/listen*.wav ~/follow_up.*",
        check=False,
        retries=3,
    )

    print("Ensuring SSH and wake lock are active...")
    run_ssh(
        "termux-wake-lock >/dev/null 2>&1 || true; "
        "nohup sshd >/dev/null 2>&1 &",
        check=False,
        retries=3,
    )

    print("Starting detached voice assistant...")
    run_ssh(
        "nohup python -u ~/shikel_assistant.py > ~/shike_voice.log 2>&1 < /dev/null &",
        retries=4,
    )

    print("Done deploying!")
except Exception as e:
    print("Error:", e)
