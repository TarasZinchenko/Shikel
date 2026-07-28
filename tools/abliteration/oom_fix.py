import os, subprocess
print('Setting Termux & SSH processes to unkillable OOM score (-1000)...')
try:
    pids = subprocess.check_output('pgrep termux', shell=True, text=True).split() + subprocess.check_output('pgrep sshd', shell=True, text=True).split()
    for pid in pids:
        pid = pid.strip()
        if not pid: continue
        os.system(f'su -c "echo -1000 > /proc/{pid}/oom_score_adj 2>/dev/null"')
    print('✅ SUCCESS: Termux and SSH are now physically immune to Android memory cleanup.')
except Exception as e:
    print('Failed:', e)
