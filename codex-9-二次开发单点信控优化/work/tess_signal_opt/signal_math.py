import math


def extract_phase_intervals(context):
    result = {}
    for phase_id in context["phase_order"]:
        colors = context["phase_plan"][phase_id]["colors"]
        green_interval = 0
        yellow_interval = 0
        seen_green = False
        for item in colors:
            color = item["color"]
            interval = int(item["interval"])
            if color == "绿":
                green_interval = interval
                seen_green = True
            elif color == "黄":
                yellow_interval = interval
        result[phase_id] = {
            "phase_id": phase_id,
            "phase_label": context["phase_plan"][phase_id]["phase_label"],
            "start_time": 0,
            "green_interval": green_interval,
            "yellow_interval": yellow_interval,
            "all_red_interval": 0,
        }
    return result


def compute_webster_plan(context, phase_hourly_flow, capacity=1400, min_cycle=100, max_cycle=200):
    phase_intervals = extract_phase_intervals(context)
    phase_ids = context["phase_order"]
    lost_time = sum(phase_intervals[phase_id]["yellow_interval"] for phase_id in phase_ids)

    flow_ratios = []
    for phase_id in phase_ids:
        flow = max(float(phase_hourly_flow.get(str(phase_id), phase_hourly_flow.get(phase_id, 0.0))), 0.0)
        flow_ratios.append(flow / float(capacity))

    total_y = sum(flow_ratios)
    if total_y <= 0:
        total_y = 0.01
    if total_y >= 0.95:
        total_y = 0.95

    cycle = int(math.ceil(lost_time / (1 - total_y)))
    cycle = max(min_cycle, min(max_cycle, cycle))
    effective_green_total = max(cycle - lost_time, len(phase_ids) * 10)

    greens = []
    allocated = 0
    for index, phase_id in enumerate(phase_ids):
        if index == len(phase_ids) - 1:
            green = effective_green_total - allocated
        else:
            green = int(math.floor(flow_ratios[index] / total_y * effective_green_total))
            green = max(green, 10)
            allocated += green
        greens.append(green)

    diff = effective_green_total - sum(greens)
    greens[-1] += diff

    new_plan = {}
    cursor = 0
    for index, phase_id in enumerate(phase_ids):
        interval = phase_intervals[phase_id]
        green = int(max(greens[index], 10))
        yellow = int(interval["yellow_interval"])
        new_plan[phase_id] = {
            "phase_id": phase_id,
            "phase_label": interval["phase_label"],
            "start_time": cursor,
            "green_interval": green,
            "yellow_interval": yellow,
            "all_red_interval": 0,
        }
        cursor += green + yellow

    return {
        "cycle_time": cycle,
        "capacity": capacity,
        "phase_plan": new_plan,
        "phase_flow_vphpl": {str(k): float(v) for k, v in phase_hourly_flow.items()},
    }
