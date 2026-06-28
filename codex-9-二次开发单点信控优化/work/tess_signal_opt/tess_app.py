import argparse
import csv
import json
import os
import sys
from collections import defaultdict

from bootstrap import ensure_tess_runtime
from case_sqlite import load_case_context

ensure_tess_runtime()

from PySide2.QtCore import QObject, Qt, QTimer, Signal
from PySide2.QtWidgets import QApplication
from tessng import Online, PyCustomerNet, PyCustomerSimulator, TessPlugin, TessngFactory, UnitOfMeasure, tessngIFace


SIM_DURATION_SECONDS = 1810
AGGREGATE_INTERVAL_SECONDS = 300


def _safe_name(prefix, phase_id, link_id, lane_number):
    return f"{prefix}_P{phase_id}_L{link_id}_N{lane_number}"


def _append_debug(output_dir, message):
    os.makedirs(output_dir, exist_ok=True)
    with open(os.path.join(output_dir, "debug.log"), "a", encoding="utf-8") as fh:
        fh.write(message + "\n")


class ExperimentNet(PyCustomerNet):
    def __init__(self, scenario, output_dir, plan_path):
        super().__init__()
        self.scenario = scenario
        self.output_dir = output_dir
        self.plan_path = plan_path
        self.context = None

    def afterLoadNet(self):
        iface = tessngIFace()
        netiface = iface.netInterface()
        simuiface = iface.simuInterface()
        self.context = load_case_context(netiface.netFilePath())
        _append_debug(self.output_dir, "afterLoadNet")

        simuiface.setSimuIntervalScheming(SIM_DURATION_SECONDS)
        simuiface.setAcceMultiples(20)

        for phase_id in self.context["phase_order"]:
            for lane_info in self.context["phase_lanes"][phase_id]:
                lane = netiface.findLane(lane_info["lane_id"])
                if lane is None:
                    continue
                collector = netiface.createVehiCollectorOnLink(
                    lane,
                    min(max(lane.length(UnitOfMeasure.Metric) - 35, 15), lane.length(UnitOfMeasure.Metric) - 5),
                    UnitOfMeasure.Metric,
                )
                if collector is not None:
                    collector.setName(_safe_name("AI_COL", phase_id, lane_info["link_id"], lane_info["lane_number"]))
                    collector.setAggregateInterval(AGGREGATE_INTERVAL_SECONDS)
                    collector.setFromTime(1)
                    collector.setToTime(3600)

                counter = netiface.createVehiQueueCounterOnLink(
                    lane,
                    max(lane.length(UnitOfMeasure.Metric) - 8, 3),
                    UnitOfMeasure.Metric,
                )
                if counter is not None:
                    counter.setName(_safe_name("AI_Q", phase_id, lane_info["link_id"], lane_info["lane_number"]))
                    counter.setAggregateInterval(AGGREGATE_INTERVAL_SECONDS)
                    counter.setFromTime(1)
                    counter.setToTime(3600)

        for phase_id, pairs in self.context["movement_pairs"].items():
            for pair in pairs:
                start_link = netiface.findLink(pair["start_link_id"])
                end_link = netiface.findLink(pair["end_link_id"])
                if start_link is None or end_link is None:
                    continue
                created = netiface.createVehicleTravelDetector_link2link(
                    start_link,
                    end_link,
                    20,
                    20,
                    UnitOfMeasure.Metric,
                )
                if isinstance(created, list):
                    detectors = created
                elif created is None:
                    detectors = []
                else:
                    detectors = [created]
                for detector in detectors:
                    if detector is None:
                        continue
                    detector.setName(
                        "AI_T_P{phase}_S{start}_E{end}".format(
                            phase=phase_id,
                            start=pair["start_link_id"],
                            end=pair["end_link_id"],
                        )
                    )
                    detector.setAggregateInterval(AGGREGATE_INTERVAL_SECONDS)
                    detector.setFromTime(1)
                    detector.setToTime(3600)

        if self.plan_path:
            with open(self.plan_path, "r", encoding="utf-8") as fh:
                plan_payload = json.load(fh)
            self.apply_plan(netiface, plan_payload)
            self.context["cycle_time"] = int(plan_payload["cycle_time"])

        netiface.saveRoadNet()
        _append_debug(self.output_dir, "instrumentation_saved")

    def apply_plan(self, netiface, plan_payload):
        plan = netiface.findSignalPlanById(self.context["signal_plan_id"])
        if plan is None:
            return
        plan.setCycleTime(int(plan_payload["cycle_time"]))
        for phase_id, phase_data in plan_payload["phase_plan"].items():
            phase = netiface.findSignalPhase(int(phase_id))
            if phase is None:
                continue
            color_list = []
            if int(phase_data["start_time"]) > 0:
                color_list.append(Online.ColorInterval("红", int(phase_data["start_time"])))
            color_list.append(Online.ColorInterval("绿", int(phase_data["green_interval"])))
            color_list.append(Online.ColorInterval("黄", int(phase_data["yellow_interval"])))
            tail_red = int(plan_payload["cycle_time"]) - (
                int(phase_data["start_time"])
                + int(phase_data["green_interval"])
                + int(phase_data["yellow_interval"])
            )
            if tail_red > 0:
                color_list.append(Online.ColorInterval("红", tail_red))
            phase.setColorList(color_list)


class ExperimentSimulator(QObject, PyCustomerSimulator):
    stop_signal = Signal()

    def __init__(self, scenario, output_dir, net):
        QObject.__init__(self)
        PyCustomerSimulator.__init__(self)
        self.scenario = scenario
        self.output_dir = output_dir
        self.net = net
        self.context = {}
        self.collector_rows = []
        self.queue_rows = []
        self.travel_rows = []
        self.seen_collector = set()
        self.seen_queue = set()
        self.seen_travel = set()

    def afterOneStep(self):
        iface = tessngIFace()
        simuiface = iface.simuInterface()
        now_ms = simuiface.simuTimeIntervalWithAcceMutiples()
        if now_ms <= 1000:
            _append_debug(self.output_dir, "afterOneStep_started")

        for item in simuiface.getVehisInfoAggregated():
            key = (item.collectorId, item.fromTime, item.toTime)
            if key in self.seen_collector:
                continue
            self.seen_collector.add(key)
            self.collector_rows.append(
                {
                    "scenario": self.scenario,
                    "collector_id": item.collectorId,
                    "from_time": item.fromTime,
                    "to_time": item.toTime,
                    "vehi_count": item.vehiCount,
                    "speed": getattr(item, "speed", None),
                }
            )

        for item in simuiface.getVehisQueueAggregated():
            key = (item.counterId, item.fromTime, item.toTime)
            if key in self.seen_queue:
                continue
            self.seen_queue.add(key)
            self.queue_rows.append(
                {
                    "scenario": self.scenario,
                    "counter_id": item.counterId,
                    "from_time": item.fromTime,
                    "to_time": item.toTime,
                    "avg_queue_length": item.avgQueueLength,
                    "max_queue_length": item.maxQueueLength,
                    "avg_vehi_count": item.avgVehiCount,
                }
            )

        for item in simuiface.getVehisTravelAggregated():
            key = (item.detectedId, item.fromTime, item.toTime)
            if key in self.seen_travel:
                continue
            self.seen_travel.add(key)
            self.travel_rows.append(
                {
                    "scenario": self.scenario,
                    "detected_id": item.detectedId,
                    "from_time": item.fromTime,
                    "to_time": item.toTime,
                    "vehi_count": item.vehiCount,
                    "avg_travel_time": item.avgTravelTime,
                    "avg_delay": item.avgDelay,
                    "avg_travel_distance": item.avgTravelDistance,
                }
            )

        if now_ms >= SIM_DURATION_SECONDS * 1000:
            _append_debug(self.output_dir, "request_stop")
            simuiface.stopSimu()

    def afterStop(self):
        _append_debug(self.output_dir, "afterStop")
        self._write_outputs()
        QTimer.singleShot(500, QApplication.instance().quit)

    def _meta_for_lane_name(self, prefix, phase_lanes):
        meta = {}
        for phase_id, lane_items in phase_lanes.items():
            for item in lane_items:
                meta[_safe_name(prefix, phase_id, item["link_id"], item["lane_number"])] = item
        return meta

    def _meta_for_travel_name(self, movement_pairs):
        meta = {}
        for phase_id, pairs in movement_pairs.items():
            for pair in pairs:
                meta[
                    "AI_T_P{phase}_S{start}_E{end}".format(
                        phase=phase_id, start=pair["start_link_id"], end=pair["end_link_id"]
                    )
                ] = pair
        return meta

    def _write_outputs(self):
        os.makedirs(self.output_dir, exist_ok=True)
        self.context = self.net.context or {}
        netiface = tessngIFace().netInterface()

        collector_meta = {}
        for collector in netiface.vehiInfoCollectors():
            collector_meta[collector.id()] = collector.collName()
        queue_meta = {}
        for counter in netiface.vehiQueueCounters():
            queue_meta[counter.id()] = counter.counterName()
        travel_meta = {}
        for detector in netiface.vehiTravelDetectors():
            travel_meta[detector.id()] = detector.detectorName()

        lane_lookup = self._meta_for_lane_name("AI_COL", self.context["phase_lanes"])
        queue_lookup = self._meta_for_lane_name("AI_Q", self.context["phase_lanes"])
        travel_lookup = self._meta_for_travel_name(self.context["movement_pairs"])

        collector_csv = os.path.join(self.output_dir, "collector_records.csv")
        with open(collector_csv, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(
                fh,
                fieldnames=[
                    "scenario",
                    "collector_id",
                    "collector_name",
                    "phase_id",
                    "phase_label",
                    "link_id",
                    "lane_number",
                    "from_time",
                    "to_time",
                    "vehi_count",
                    "flow_vph",
                ],
            )
            writer.writeheader()
            for row in self.collector_rows:
                name = collector_meta.get(row["collector_id"], "")
                meta = lane_lookup.get(name, {})
                interval = max((row["to_time"] - row["from_time"]), 1)
                writer.writerow(
                    {
                        "scenario": row["scenario"],
                        "collector_id": row["collector_id"],
                        "collector_name": name,
                        "phase_id": meta.get("phase_id"),
                        "phase_label": meta.get("phase_label"),
                        "link_id": meta.get("link_id"),
                        "lane_number": meta.get("lane_number"),
                        "from_time": row["from_time"],
                        "to_time": row["to_time"],
                        "vehi_count": row["vehi_count"],
                        "flow_vph": row["vehi_count"] / interval * 3600.0,
                    }
                )

        queue_csv = os.path.join(self.output_dir, "queue_records.csv")
        with open(queue_csv, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(
                fh,
                fieldnames=[
                    "scenario",
                    "counter_id",
                    "counter_name",
                    "phase_id",
                    "phase_label",
                    "link_id",
                    "lane_number",
                    "from_time",
                    "to_time",
                    "avg_queue_length",
                    "max_queue_length",
                    "avg_vehi_count",
                ],
            )
            writer.writeheader()
            for row in self.queue_rows:
                name = queue_meta.get(row["counter_id"], "")
                meta = queue_lookup.get(name, {})
                writer.writerow(
                    {
                        "scenario": row["scenario"],
                        "counter_id": row["counter_id"],
                        "counter_name": name,
                        "phase_id": meta.get("phase_id"),
                        "phase_label": meta.get("phase_label"),
                        "link_id": meta.get("link_id"),
                        "lane_number": meta.get("lane_number"),
                        "from_time": row["from_time"],
                        "to_time": row["to_time"],
                        "avg_queue_length": row["avg_queue_length"],
                        "max_queue_length": row["max_queue_length"],
                        "avg_vehi_count": row["avg_vehi_count"],
                    }
                )

        travel_csv = os.path.join(self.output_dir, "travel_records.csv")
        with open(travel_csv, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(
                fh,
                fieldnames=[
                    "scenario",
                    "detected_id",
                    "detector_name",
                    "phase_id",
                    "phase_label",
                    "start_link_id",
                    "end_link_id",
                    "from_time",
                    "to_time",
                    "vehi_count",
                    "avg_travel_time",
                    "avg_delay",
                    "avg_travel_distance",
                ],
            )
            writer.writeheader()
            for row in self.travel_rows:
                name = travel_meta.get(row["detected_id"], "")
                meta = travel_lookup.get(name, {})
                writer.writerow(
                    {
                        "scenario": row["scenario"],
                        "detected_id": row["detected_id"],
                        "detector_name": name,
                        "phase_id": meta.get("phase_id"),
                        "phase_label": meta.get("phase_label"),
                        "start_link_id": meta.get("start_link_id"),
                        "end_link_id": meta.get("end_link_id"),
                        "from_time": row["from_time"],
                        "to_time": row["to_time"],
                        "vehi_count": row["vehi_count"],
                        "avg_travel_time": row["avg_travel_time"],
                        "avg_delay": row["avg_delay"],
                        "avg_travel_distance": row["avg_travel_distance"],
                    }
                )

        summary = {
            "scenario": self.scenario,
            "signal_plan_id": self.context["signal_plan_id"],
            "cycle_time": self.context["cycle_time"],
            "phase_summary": {},
        }

        collector_phase = defaultdict(list)
        for row in self.collector_rows:
            name = collector_meta.get(row["collector_id"], "")
            meta = lane_lookup.get(name)
            if not meta:
                continue
            collector_phase[meta["phase_id"]].append(row)

        queue_phase = defaultdict(list)
        for row in self.queue_rows:
            name = queue_meta.get(row["counter_id"], "")
            meta = queue_lookup.get(name)
            if not meta:
                continue
            queue_phase[meta["phase_id"]].append(row)

        travel_phase = defaultdict(list)
        for row in self.travel_rows:
            name = travel_meta.get(row["detected_id"], "")
            meta = travel_lookup.get(name)
            if not meta:
                continue
            travel_phase[meta["phase_id"]].append(row)

        sim_hours = SIM_DURATION_SECONDS / 3600.0
        for phase_id in self.context["phase_order"]:
            lane_count = len(self.context["phase_lanes"][phase_id])
            total_count = sum(item["vehi_count"] for item in collector_phase.get(phase_id, []))
            phase_flow = total_count / max(sim_hours * lane_count, 1e-6)

            queue_items = queue_phase.get(phase_id, [])
            travel_items = travel_phase.get(phase_id, [])
            travel_vehi = sum(item["vehi_count"] for item in travel_items) or 1
            summary["phase_summary"][str(phase_id)] = {
                "phase_label": self.context["phase_plan"][phase_id]["phase_label"],
                "lane_count": lane_count,
                "hourly_flow_vphpl": phase_flow,
                "avg_queue_length_m": (
                    sum(item["avg_queue_length"] for item in queue_items) / len(queue_items)
                    if queue_items
                    else 0.0
                ),
                "max_queue_length_m": max((item["max_queue_length"] for item in queue_items), default=0.0),
                "avg_travel_time_s": (
                    sum(item["avg_travel_time"] * item["vehi_count"] for item in travel_items) / travel_vehi
                    if travel_items
                    else 0.0
                ),
                "avg_delay_s": (
                    sum(item["avg_delay"] * item["vehi_count"] for item in travel_items) / travel_vehi
                    if travel_items
                    else 0.0
                ),
            }

        with open(os.path.join(self.output_dir, "summary.json"), "w", encoding="utf-8") as fh:
            json.dump(summary, fh, ensure_ascii=False, indent=2)


class ExperimentPlugin(TessPlugin):
    def __init__(self, scenario, output_dir, plan_path):
        super().__init__()
        self.scenario = scenario
        self.output_dir = output_dir
        self.plan_path = plan_path
        self.net = None
        self.simu = None

    def init(self):
        self.net = ExperimentNet(self.scenario, self.output_dir, self.plan_path)
        self.simu = ExperimentSimulator(self.scenario, self.output_dir, self.net)
        iface = tessngIFace()
        guiiface = iface.guiInterface()
        win = guiiface.mainWindow()
        self.simu.stop_signal.connect(win.doStopSimu, Qt.QueuedConnection)

    def customerNet(self):
        return self.net

    def customerSimulator(self):
        return self.simu


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--net-path", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--plan-json")
    args = parser.parse_args()

    app = QApplication()
    config = {
        "__workspace": r"D:\TESSNG\V4.1.1",
        "__netfilepath": args.net_path,
        "__simuafterload": True,
        "__custsimubysteps": False,
    }
    plugin = ExperimentPlugin(args.scenario, args.output_dir, args.plan_json)
    factory = TessngFactory()
    tessng = factory.build(plugin, config)
    if tessng is None:
        sys.exit(1)
    QTimer.singleShot(900000, app.quit)
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
