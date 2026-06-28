from tessng import TessPlugin

from ProbeNet import ProbeNet


class ProbePlugin(TessPlugin):
    def __init__(self, output_path):
        super().__init__()
        self.output_path = output_path
        self.net = None

    def init(self):
        self.net = ProbeNet(self.output_path)

    def customerNet(self):
        return self.net
