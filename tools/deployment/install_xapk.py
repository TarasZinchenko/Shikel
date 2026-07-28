import os
import glob
import subprocess
import re

print("Installing Tailscale XAPK via Python...")
apks = glob.glob('/data/data/com.termux/files/home/tailscale_update/*.apk')
if not apks:
    print("No APKs found!")
    exit(1)

total_size = sum(os.path.getsize(f) for f in apks)
print(f"Total size: {total_size} bytes")

res = subprocess.check_output(['pm', 'install-create', '-S', str(total_size)], text=True)
match = re.search(r'\[(\d+)\]', res)
if not match:
    print("Failed to get session ID:", res)
    exit(1)

session_id = match.group(1)
print(f"Session ID created: {session_id}")

for i, apk in enumerate(apks):
    name = os.path.basename(apk)
    size = os.path.getsize(apk)
    print(f"Writing {name} ({size} bytes)...")
    cmd = ['pm', 'install-write', '-S', str(size), session_id, f"split_{i}", apk]
    subprocess.run(cmd, check=True)

print("Committing installation...")
subprocess.run(['pm', 'install-commit', session_id], check=True)
print("SUCCESS!")
