import subprocess
import sys

# 运行迁移脚本
result = subprocess.run(
    [sys.executable, 'migrate_db.py'],
    capture_output=True,
    text=True
)

print("STDOUT:")
print(result.stdout)
print("\nSTDERR:")
print(result.stderr)
print("\nReturn code:", result.returncode)
