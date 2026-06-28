import sqlite3


PHASE_LABELS = {
    5: "东西直行",
    6: "东西左转",
    7: "南北直行",
    8: "南北左转",
}


def _fetch_all(cursor, sql, params=()):
    return [dict(row) for row in cursor.execute(sql, params).fetchall()]


def load_case_context(net_path):
    conn = sqlite3.connect(net_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    signal_plan = _fetch_all(cur, "select * from SignalPlan order by SignalPlanId limit 1")[0]
    signal_colors = _fetch_all(
        cur,
        "select signalPhaseID, serialNumber, color, timeLength from SignalColor order by signalPhaseID, serialNumber",
    )
    phase_rows = _fetch_all(
        cur,
        """
        select sl.signalPhaseID as phase_id,
               sl.signalLampID as signal_lamp_id,
               sl.laneID as lane_id,
               la.LinkID as link_id,
               la.SerialNumber as lane_number
        from SignalLamp sl
        join Lane la on la.LaneID = sl.laneID
        order by sl.signalPhaseID, sl.signalLampID
        """,
    )
    link_rows = _fetch_all(
        cur,
        "select LinkID as link_id, LinkName as link_name, Length as length_m, laneNumber as lane_count from Link order by LinkID",
    )
    connector_rows = _fetch_all(
        cur,
        """
        select lc.connID as connector_id,
               lc.StartLaneID as start_lane_id,
               la1.LinkID as start_link_id,
               la1.SerialNumber as start_lane_number,
               lc.EndLaneID as end_lane_id,
               la2.LinkID as end_link_id,
               la2.SerialNumber as end_lane_number
        from LaneConnector lc
        join Lane la1 on la1.LaneID = lc.StartLaneID
        join Lane la2 on la2.LaneID = lc.EndLaneID
        order by lc.connID
        """,
    )
    conn.close()

    link_map = {row["link_id"]: row for row in link_rows}
    lane_phase_map = {}
    phase_lanes = {}
    for row in phase_rows:
        phase_id = row["phase_id"]
        row["phase_label"] = PHASE_LABELS.get(phase_id, str(phase_id))
        lane_phase_map[row["lane_id"]] = row
        phase_lanes.setdefault(phase_id, []).append(row)

    movement_pairs = {}
    for connector in connector_rows:
        phase_info = lane_phase_map.get(connector["start_lane_id"])
        if not phase_info:
            continue
        phase_id = phase_info["phase_id"]
        pair = {
            "phase_id": phase_id,
            "phase_label": PHASE_LABELS.get(phase_id, str(phase_id)),
            "start_link_id": connector["start_link_id"],
            "start_lane_id": connector["start_lane_id"],
            "start_lane_number": connector["start_lane_number"],
            "end_link_id": connector["end_link_id"],
            "end_lane_id": connector["end_lane_id"],
            "end_lane_number": connector["end_lane_number"],
            "connector_id": connector["connector_id"],
        }
        movement_pairs.setdefault(phase_id, [])
        if not any(
            p["start_link_id"] == pair["start_link_id"] and p["end_link_id"] == pair["end_link_id"]
            for p in movement_pairs[phase_id]
        ):
            movement_pairs[phase_id].append(pair)

    phase_plan = {}
    for row in signal_colors:
        phase_plan.setdefault(
            row["signalPhaseID"],
            {
                "phase_id": row["signalPhaseID"],
                "phase_label": PHASE_LABELS.get(row["signalPhaseID"], str(row["signalPhaseID"])),
                "colors": [],
            },
        )["colors"].append({"color": row["color"], "interval": row["timeLength"]})

    return {
        "net_path": net_path,
        "signal_plan_id": signal_plan["SignalPlanId"],
        "signal_plan_name": signal_plan["name"],
        "cycle_time": signal_plan["cycle"],
        "phase_difference": signal_plan["phasedifference"],
        "phase_order": sorted(phase_lanes.keys()),
        "phase_lanes": phase_lanes,
        "movement_pairs": movement_pairs,
        "phase_plan": phase_plan,
        "link_map": link_map,
    }
