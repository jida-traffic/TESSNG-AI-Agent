import os
import sys

from bootstrap import ensure_tess_runtime

ensure_tess_runtime()

from PySide2.QtCore import QTimer
from PySide2.QtWidgets import QApplication

from tessng import TessngFactory
from ProbePlugin import ProbePlugin


if __name__ == "__main__":
    output_path = os.path.join(os.path.dirname(__file__), "outputs", "network_probe.json")
    config = {
        "__workspace": r"D:\TESSNG\V4.1.1",
        "__netfilepath": r"C:\Users\Administrator\Desktop\教学视频案例-机动车交叉口.tess",
        "__simuafterload": False,
        "__custsimubysteps": False,
    }
    app = QApplication()
    plugin = ProbePlugin(output_path)
    factory = TessngFactory()
    tessng = factory.build(plugin, config)
    if tessng is None:
        sys.exit(1)
    QTimer.singleShot(15000, app.quit)
    sys.exit(app.exec_())
