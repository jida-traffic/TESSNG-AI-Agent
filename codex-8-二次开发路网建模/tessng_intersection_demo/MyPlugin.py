from tessng import TessPlugin

from MyNet import MyNet
from MySimulator import MySimulator


class MyPlugin(TessPlugin):
    def __init__(self):
        super().__init__()
        self._net = MyNet()
        self._simulator = MySimulator()

    def init(self) -> None:
        if self._net is None:
            self._net = MyNet()
        if self._simulator is None:
            self._simulator = MySimulator()

    def customerNet(self):
        return self._net

    def customerSimulator(self):
        return self._simulator
