import os
import sys


def ensure_tess_runtime():
    env_root = r"D:\Anaconda\envs\tess"
    site_packages = os.path.join(env_root, "Lib", "site-packages")
    extra_paths = [
        os.path.join(site_packages, "PySide2"),
        os.path.join(site_packages, "shiboken2"),
        os.path.join(site_packages, "tessng"),
        env_root,
        os.path.join(env_root, "Library", "bin"),
        os.path.join(env_root, "Scripts"),
    ]
    os.environ["PATH"] = ";".join(extra_paths + [os.environ.get("PATH", "")])
    if site_packages not in sys.path:
        sys.path.insert(0, site_packages)
