from PySide2.QtCore import QPointF
from tessng import Online, PyCustomerNet, UnitOfMeasure, tessngIFace


class MyNet(PyCustomerNet):
    def __init__(self):
        super().__init__()
        self.iface = None
        self.netiface = None
        self.links = {}
        self.connectors = {}
        self.dispatch_points = {}

    def afterLoadNet(self) -> None:
        self.iface = tessngIFace()
        self.netiface = self.iface.netInterface()
        if self.netiface is None:
            print("NetInterface 不可用，未执行交叉口创建。")
            return

        if self.netiface.linkCount() > 0:
            print("当前路网已有对象，跳过自动建模。")
            return

        self.build_intersection()

    def build_intersection(self) -> None:
        self._create_links()
        self._create_connectors()
        self._create_dispatch_points()
        print("交叉口已创建：8 条路段，12 条连接段，4 个发车点。")

    def _create_links(self) -> None:
        metric = UnitOfMeasure.Metric
        lane_count = 2

        link_specs = [
            ("west_in", [QPointF(-260, 6), QPointF(-25, 6)], "西进口"),
            ("east_out", [QPointF(25, 6), QPointF(260, 6)], "东出口"),
            ("east_in", [QPointF(260, -6), QPointF(25, -6)], "东进口"),
            ("west_out", [QPointF(-25, -6), QPointF(-260, -6)], "西出口"),
            ("north_in", [QPointF(-6, -260), QPointF(-6, -25)], "北进口"),
            ("south_out", [QPointF(-6, 25), QPointF(-6, 260)], "南出口"),
            ("south_in", [QPointF(6, 260), QPointF(6, 25)], "南进口"),
            ("north_out", [QPointF(6, -25), QPointF(6, -260)], "北出口"),
        ]

        for key, points, name in link_specs:
            link = self.netiface.createLink(points, lane_count, name, True, metric)
            if link is None:
                raise RuntimeError("创建路段失败: {}".format(name))
            link.setLimitSpeed(50)
            self.links[key] = link

    def _create_connectors(self) -> None:
        turn_specs = [
            ("west_straight", "west_in", "east_out", [1, 2], [1, 2], "西进口-直行"),
            ("west_right", "west_in", "south_out", [1], [1], "西进口-右转"),
            ("west_left", "west_in", "north_out", [2], [2], "西进口-左转"),
            ("east_straight", "east_in", "west_out", [1, 2], [1, 2], "东进口-直行"),
            ("east_right", "east_in", "north_out", [1], [1], "东进口-右转"),
            ("east_left", "east_in", "south_out", [2], [2], "东进口-左转"),
            ("north_straight", "north_in", "south_out", [1, 2], [1, 2], "北进口-直行"),
            ("north_right", "north_in", "west_out", [1], [1], "北进口-右转"),
            ("north_left", "north_in", "east_out", [2], [2], "北进口-左转"),
            ("south_straight", "south_in", "north_out", [1, 2], [1, 2], "南进口-直行"),
            ("south_right", "south_in", "east_out", [1], [1], "南进口-右转"),
            ("south_left", "south_in", "west_out", [2], [2], "南进口-左转"),
        ]

        for key, from_key, to_key, from_lanes, to_lanes, name in turn_specs:
            connector = self.netiface.createConnector(
                self.links[from_key].id(),
                self.links[to_key].id(),
                from_lanes,
                to_lanes,
                name,
                True,
            )
            if connector is None:
                raise RuntimeError("创建连接段失败: {}".format(name))
            self.connectors[key] = connector

    def _create_dispatch_points(self) -> None:
        vehi_comp_id = self._ensure_vehicle_composition()
        dispatch_specs = [
            ("west_in", "西进口发车点", 8, 360),
            ("east_in", "东进口发车点", 8, 360),
            ("north_in", "北进口发车点", 10, 300),
            ("south_in", "南进口发车点", 10, 300),
        ]

        for link_key, dp_name, interval, vehi_count in dispatch_specs:
            dispatch_point = self.netiface.createDispatchPoint(
                self.links[link_key],
                dp_name,
                True,
            )
            if dispatch_point is None:
                raise RuntimeError("创建发车点失败: {}".format(dp_name))
            dispatch_point.addDispatchInterval(vehi_comp_id, interval, vehi_count)
            self.dispatch_points[link_key] = dispatch_point

    def _ensure_vehicle_composition(self) -> int:
        vehi_comp = [
            Online.VehiComposition(1, 70),
            Online.VehiComposition(2, 20),
            Online.VehiComposition(4, 10),
        ]
        vehi_comp_id = self.netiface.createVehicleComposition("交叉口车辆组成", vehi_comp)
        if vehi_comp_id <= 0:
            print("车辆组成创建失败，回退使用默认车辆组成 ID=1。")
            return 1
        return vehi_comp_id
