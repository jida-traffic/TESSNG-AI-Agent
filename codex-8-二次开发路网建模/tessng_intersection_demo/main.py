import os
import sys


TESSNG_HOME = r"D:\TESSNG\V5.0.0"
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE_DIR = os.path.join(PROJECT_DIR, "WorkSpace")


def bootstrap_tessng_runtime() -> None:
    os.makedirs(WORKSPACE_DIR, exist_ok=True)
    os.environ["PATH"] = TESSNG_HOME + os.pathsep + os.environ.get("PATH", "")
    if hasattr(os, "add_dll_directory") and os.path.isdir(TESSNG_HOME):
        os.add_dll_directory(TESSNG_HOME)


bootstrap_tessng_runtime()

from PySide2.QtWidgets import QApplication
from tessng import TessngFactory

from MyPlugin import MyPlugin


def main() -> int:
    app = QApplication(sys.argv)

    config = {
        "__workspace": TESSNG_HOME,
        "__netfilepath": "",
        "__simuafterload": False,
        "__custsimubysteps": False,
    }

    factory = TessngFactory()
    plugin = MyPlugin()
    tessng = factory.build(plugin, config)
    if tessng is None:
        print("TESSNG 启动失败，请检查授权、tessng 包和 DLL 路径。")
        return 1

    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
