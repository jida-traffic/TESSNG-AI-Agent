from tessng import PyCustomerSimulator, tessngIFace


class MySimulator(PyCustomerSimulator):
    def __init__(self):
        super().__init__()
        self.iface = None
        self.simuiface = None

    def beforeStart(self, keepOn: bool) -> None:
        self.iface = tessngIFace()
        self.simuiface = self.iface.simuInterface()
        if self.simuiface is None:
            return

        self.simuiface.setRandSeed(42)
        self.simuiface.setSimuIntervalScheming(3600)
        self.simuiface.setSimuAccuracy(10)
        self.simuiface.setAcceMultiples(5)
