import os
import sys


def ensure_tess_runtime():
    env_root = r"D:\Anaconda\envs\tess"
    extra_paths = [
        os.path.join(env_root, "Lib", "site-packages", "PySide2"),
        os.path.join(env_root, "Lib", "site-packages", "shiboken2"),
        os.path.join(env_root, "Lib", "site-packages", "tessng"),
        env_root,
        os.path.join(env_root, "Library", "bin"),
        os.path.join(env_root, "Scripts"),
    ]
    os.environ["PATH"] = ";".join(extra_paths + [os.environ.get("PATH", "")])
    if env_root not in sys.path:
        sys.path.insert(0, os.path.join(env_root, "Lib", "site-packages"))
