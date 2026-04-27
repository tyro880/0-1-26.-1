import subprocess
import sys

result = subprocess.run(
    [sys.executable, 'migrate_db2.py'],
    capture_output=True,
    text=True
)

print("STDOUT:")
print(result.stdout)
print("\nSTDERR:")
print(result.stderr)
print("\nReturn code:", result.returncode)
