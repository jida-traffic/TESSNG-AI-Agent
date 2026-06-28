import json
import os
import traceback

from PySide2.QtCore import QTimer
from PySide2.QtWidgets import QApplication

from tessng import PyCustomerNet, UnitOfMeasure, tessngIFace


class ProbeNet(PyCustomerNet):
    def __init__(self, output_path):
        super().__init__()
        self.output_path = output_path

    def afterLoadNet(self):
        os.makedirs(os.path.dirname(self.output_path), exist_ok=True)
        try:
            iface = tessngIFace()
            netiface = iface.netInterface()
            data = {
                "net_file_path": netiface.netFilePath(),
                "links": [],
                "signal_plans": [],
                "collectors": [],
                "queue_counters": [],
                "travel_detectors": [],
            }

            for link_id in netiface.linkIds():
                link = netiface.findLink(link_id)
                if link is None:
                    continue
                link_entry = {
                    "id": link.id(),
                    "name": link.name(),
                    "length_m": link.length(UnitOfMeasure.Metric),
                    "lane_count": link.laneCount(),
                    "lanes": [],
                }
                for lane in link.lanes():
                    lane_entry = {
                        "id": lane.id(),
                        "number": lane.number(),
                        "length_m": lane.length(UnitOfMeasure.Metric),
                        "to_lane_connectors": [],
                    }
                    for lane_connector in lane.toLaneConnectors():
                        to_lane = lane_connector.toLane()
                        to_link = to_lane.link() if to_lane is not None else None
                        lane_entry["to_lane_connectors"].append(
                            {
                                "id": lane_connector.id(),
                                "length_m": lane_connector.length(UnitOfMeasure.Metric),
                                "to_lane_id": to_lane.id() if to_lane is not None else None,
                                "to_link_id": to_link.id() if to_link is not None else None,
                                "to_link_name": to_link.name() if to_link is not None else None,
                            }
                        )
                    link_entry["lanes"].append(lane_entry)
                data["links"].append(link_entry)

            for plan_id in netiface.signalPlanIds():
                plan = netiface.findSignalPlanById(plan_id)
                if plan is None:
                    continue
                plan_entry = {
                    "id": plan.id(),
                    "name": plan.name(),
                    "cycle_time": plan.cycleTime(),
                    "phases": [],
                }
                for phase in plan.phases():
                    phase_entry = {
                        "id": phase.id(),
                        "name": phase.phaseName(),
                        "colors": [
                            {"color": item.color, "interval": item.interval}
                            for item in phase.listColor()
                        ],
                        "signal_lamps": [],
                    }
                    for lamp in phase.signalLamps():
                        lane_object = lamp.laneObject()
                        lane = lane_object.castToLane() if lane_object is not None else None
                        link = lane.link() if lane is not None else None
                        phase_entry["signal_lamps"].append(
                            {
                                "id": lamp.id(),
                                "name": lamp.name(),
                                "lane_id": lane.id() if lane is not None else None,
                                "lane_number": lane.number() if lane is not None else None,
                                "link_id": link.id() if link is not None else None,
                                "link_name": link.name() if link is not None else None,
                            }
                        )
                    plan_entry["phases"].append(phase_entry)
                data["signal_plans"].append(plan_entry)

            with open(self.output_path, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=2)
        except Exception:
            with open(self.output_path.replace(".json", "_error.txt"), "w", encoding="utf-8") as fh:
                fh.write(traceback.format_exc())
        QTimer.singleShot(500, QApplication.instance().quit)
