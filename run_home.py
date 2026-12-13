#!/usr/bin/env python3
"""Install locked dependencies and run the update on this computer's network."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
TOOLS = ROOT / ".iptv-tools"
VENV = ROOT / ".iptv-venv"


def python_in(folder):
    return folder / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*args, **kwargs):
    print("+", " ".join(map(str, args)), flush=True)
    subprocess.run(list(map(str, args)), cwd=ROOT, check=True, **kwargs)


def ensure_venv(path):
    python = python_in(path)
    if path.exists() and not python.is_file():
        raise RuntimeError(f"{path} 已存在但不是有效虚拟环境，请检查该目录。")
    if not python.is_file():
        run(sys.executable, "-m", "venv", path)
    check = subprocess.run([str(python), "-c", "import sys; sys.exit(sys.version_info[:2] != (3, 13))"], cwd=ROOT)
    if check.returncode:
        raise RuntimeError(f"{path} 不是 Python 3.13 虚拟环境，请检查该目录。")
    return python


def main():
    parser = argparse.ArgumentParser(description="在当前电脑安装依赖并更新 IPTV 播放列表")
    parser.add_argument("--setup-only", action="store_true", help="只安装依赖，不更新播放列表")
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 13):
        raise RuntimeError("项目需要 Python 3.13。请使用 python3.13 run_home.py，Windows 可使用 py -3.13 run_home.py。")
    missing = [name for name in ("ffmpeg", "ffprobe") if not shutil.which(name)]
    if missing:
        raise RuntimeError("缺少 " + ", ".join(missing) + "。请安装 FFmpeg 并确保其在 PATH 中。")
    tool_python = ensure_venv(TOOLS)
    app_python = ensure_venv(VENV)
    if subprocess.run([str(tool_python), "-c", "import pipenv"], cwd=ROOT,
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        run(tool_python, "-m", "pip", "install", "pipenv")
    env = os.environ.copy()
    env["PIPENV_IGNORE_VIRTUALENVS"] = "1"
    print("正在从 Pipfile.lock 导出带哈希的依赖…", flush=True)
    result = subprocess.run([str(tool_python), "-m", "pipenv", "requirements", "--dev", "--hash"],
                            cwd=ROOT, env=env, check=True, stdout=subprocess.PIPE, text=True, encoding="utf-8")
    # The lock file's mirror may be unreachable; use a configurable index without
    # changing package versions or removing the lock file's hash checks.
    requirements = "\n".join(line for line in result.stdout.splitlines()
                             if not line.startswith(("-i ", "--index-url "))) + "\n"
    index = os.environ.get("IPTV_PYPI_INDEX", "https://pypi.org/simple")
    with tempfile.TemporaryDirectory(prefix="iptv-requirements-") as temp:
        path = Path(temp) / "requirements.txt"
        path.write_text(requirements, encoding="utf-8")
        run(app_python, "-m", "pip", "install", "--index-url", index, "-r", path)
    if not args.setup_only:
        print("依赖已就绪，开始使用当前网络更新；现有结果文件将被更新。", flush=True)
        run(app_python, "main.py")
        print("更新程序已结束，请检查配置中的结果文件和上方日志。", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, subprocess.CalledProcessError, OSError) as error:
        print(f"运行失败：{error}", file=sys.stderr)
        sys.exit(1)
