"""Package the Lambda code with a Linux build of Pillow."""
import shutil
import subprocess
import sys

shutil.rmtree("build", ignore_errors=True)
subprocess.check_call([
    sys.executable, "-m", "pip", "install", "pillow==11.3.0", "--target", "build",
    "--platform", "manylinux2014_x86_64", "--python-version", "3.13",
    "--only-binary=:all:",
])
shutil.copy("src/handler.py", "build/handler.py")
print("Build ready")
