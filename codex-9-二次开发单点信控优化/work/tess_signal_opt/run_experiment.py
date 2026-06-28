import csv
import json
import os
import shutil
import subprocess
import sys

from case_sqlite import PHASE_LABELS, load_case_context
from signal_math import compute_webster_plan


ROOT = os.path.dirname(__file__)
WORK_ROOT = os.path.join(ROOT, "artifacts")
USER_OUTPUT_ROOT = r"C:\Users\Administrator\Documents\Codex\2026-06-27\c-users-administrator-desktop-tess\outputs\tess_signal_opt"
SOURCE_NET = r"C:\Users\Administrator\Desktop\教学视频案例-机动车交叉口.tess"


def run_tess_scenario(scenario, net_path, output_dir, plan_json=None):
    env = os.environ.copy()
    env["PATH"] = ";".join(
        [
            r"D:\Anaconda\envs\tess\Lib\site-packages\tessng",
            r"D:\Anaconda\envs\tess\Lib\site-packages\PySide2",
            r"D:\Anaconda\envs\tess\Lib\site-packages\shiboken2",
            r"D:\Anaconda\envs\tess",
            r"D:\Anaconda\envs\tess\Library\bin",
            r"D:\Anaconda\envs\tess\Scripts",
            env.get("PATH", ""),
        ]
    )
    command = [
        r"D:\Anaconda\envs\tess\python.exe",
        os.path.join(ROOT, "tess_app.py"),
        "--scenario",
        scenario,
        "--net-path",
        net_path,
        "--output-dir",
        output_dir,
    ]
    if plan_json:
        command.extend(["--plan-json", plan_json])
    result = subprocess.run(command, cwd=ROOT, env=env)
    if result.returncode != 0:
        raise RuntimeError("TESSNG 场景运行失败: {0}".format(scenario))


def read_summary(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def build_comparison(baseline, optimized):
    rows = []
    for phase_id, label in PHASE_LABELS.items():
        base = baseline["phase_summary"].get(str(phase_id), {})
        opt = optimized["phase_summary"].get(str(phase_id), {})
        rows.append(
            {
                "phase_id": phase_id,
                "phase_label": label,
                "baseline_flow_vphpl": round(base.get("hourly_flow_vphpl", 0.0), 2),
                "optimized_flow_vphpl": round(opt.get("hourly_flow_vphpl", 0.0), 2),
                "baseline_avg_queue_m": round(base.get("avg_queue_length_m", 0.0), 2),
                "optimized_avg_queue_m": round(opt.get("avg_queue_length_m", 0.0), 2),
                "baseline_max_queue_m": round(base.get("max_queue_length_m", 0.0), 2),
                "optimized_max_queue_m": round(opt.get("max_queue_length_m", 0.0), 2),
                "baseline_avg_travel_s": round(base.get("avg_travel_time_s", 0.0), 2),
                "optimized_avg_travel_s": round(opt.get("avg_travel_time_s", 0.0), 2),
                "baseline_avg_delay_s": round(base.get("avg_delay_s", 0.0), 2),
                "optimized_avg_delay_s": round(opt.get("avg_delay_s", 0.0), 2),
                "queue_change_m": round(opt.get("avg_queue_length_m", 0.0) - base.get("avg_queue_length_m", 0.0), 2),
                "travel_change_s": round(opt.get("avg_travel_time_s", 0.0) - base.get("avg_travel_time_s", 0.0), 2),
                "delay_change_s": round(opt.get("avg_delay_s", 0.0) - base.get("avg_delay_s", 0.0), 2),
            }
        )
    return rows


def write_comparison_csv(rows, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_report(context, baseline, optimized, plan, comparison_rows, path):
    lines = []
    lines.append("# 单点信号控制优化与验证记录")
    lines.append("")
    lines.append("## 1. 实验对象")
    lines.append("")
    lines.append("- 原始路网: `C:\\Users\\Administrator\\Desktop\\教学视频案例-机动车交叉口.tess`")
    lines.append("- Python 环境: `conda activate tess`，Python 3.6")
    lines.append("- TESSNG 工作空间: `D:\\TESSNG\\V4.1.1`")
    lines.append("- 优化方法: 基于基线流量的 Webster 配时优化")
    lines.append("- 仿真时长: 1810 s")
    lines.append("- 集计间隔: 300 s")
    lines.append("")
    lines.append("## 2. 二次开发动作")
    lines.append("")
    lines.append("- 通过 Python 插件自动在信号控制车道上新增车辆信息采集器。")
    lines.append("- 通过 Python 插件自动在信号控制车道停止线前新增排队计数器。")
    lines.append("- 通过 Python 插件自动为 8 个典型相位流向新增行程时间检测器。")
    lines.append("- 基线场景保持原配时运行，输出各类检测结果。")
    lines.append("- 读取基线流量后，按 Webster 公式重新计算周期和各相位绿信比。")
    lines.append("- 优化场景在加载路网后直接写入新配时，再次运行并对比结果。")
    lines.append("")
    lines.append("## 3. 配时方案")
    lines.append("")
    lines.append("- 原始周期: {0} s".format(context["cycle_time"]))
    lines.append("- 优化后周期: {0} s".format(plan["cycle_time"]))
    lines.append("")
    lines.append("| 相位ID | 相位名称 | 基线单车道流量(vphpl) | 优化绿灯(s) | 黄灯(s) | 全红(s) |")
    lines.append("| --- | --- | ---: | ---: | ---: | ---: |")
    for phase_id in context["phase_order"]:
        base_flow = baseline["phase_summary"][str(phase_id)]["hourly_flow_vphpl"]
        phase_plan = plan["phase_plan"][str(phase_id)] if str(phase_id) in plan["phase_plan"] else plan["phase_plan"][phase_id]
        lines.append(
            "| {0} | {1} | {2:.2f} | {3} | {4} | {5} |".format(
                phase_id,
                PHASE_LABELS[phase_id],
                base_flow,
                phase_plan["green_interval"],
                phase_plan["yellow_interval"],
                phase_plan["all_red_interval"],
            )
        )
    lines.append("")
    lines.append("## 4. 优化效果对比")
    lines.append("")
    lines.append("| 相位ID | 相位名称 | 基线平均排队(m) | 优化平均排队(m) | 基线行程时间(s) | 优化行程时间(s) | 基线延误(s) | 优化延误(s) |")
    lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for row in comparison_rows:
        lines.append(
            "| {phase_id} | {phase_label} | {baseline_avg_queue_m} | {optimized_avg_queue_m} | {baseline_avg_travel_s} | {optimized_avg_travel_s} | {baseline_avg_delay_s} | {optimized_avg_delay_s} |".format(
                **row
            )
        )
    lines.append("")
    lines.append("## 5. 结论")
    lines.append("")
    better_queue = sum(1 for row in comparison_rows if row["queue_change_m"] < 0)
    better_delay = sum(1 for row in comparison_rows if row["delay_change_s"] < 0)
    lines.append("- 平均排队长度改善的相位数: {0} / {1}".format(better_queue, len(comparison_rows)))
    lines.append("- 平均延误改善的相位数: {0} / {1}".format(better_delay, len(comparison_rows)))
    lines.append("- 若需进一步提升效果，可继续在此插件基础上增加多时段配时或滚动自适应控制。")
    lines.append("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def main():
    os.makedirs(WORK_ROOT, exist_ok=True)
    os.makedirs(USER_OUTPUT_ROOT, exist_ok=True)

    baseline_net = os.path.join(WORK_ROOT, "baseline_case.tess")
    optimized_net = os.path.join(WORK_ROOT, "optimized_case.tess")
    shutil.copyfile(SOURCE_NET, baseline_net)
    shutil.copyfile(SOURCE_NET, optimized_net)

    baseline_output = os.path.join(USER_OUTPUT_ROOT, "baseline")
    optimized_output = os.path.join(USER_OUTPUT_ROOT, "optimized")

    run_tess_scenario("baseline", baseline_net, baseline_output)
    baseline_summary = read_summary(os.path.join(baseline_output, "summary.json"))

    context = load_case_context(baseline_net)
    phase_flow = {
        str(phase_id): baseline_summary["phase_summary"][str(phase_id)]["hourly_flow_vphpl"]
        for phase_id in context["phase_order"]
    }
    plan = compute_webster_plan(context, phase_flow)
    plan_path = os.path.join(USER_OUTPUT_ROOT, "optimized_plan.json")
    with open(plan_path, "w", encoding="utf-8") as fh:
        json.dump(plan, fh, ensure_ascii=False, indent=2)

    run_tess_scenario("optimized", optimized_net, optimized_output, plan_path)
    optimized_summary = read_summary(os.path.join(optimized_output, "summary.json"))

    comparison_rows = build_comparison(baseline_summary, optimized_summary)
    comparison_csv = os.path.join(USER_OUTPUT_ROOT, "comparison.csv")
    write_comparison_csv(comparison_rows, comparison_csv)

    report_path = os.path.join(USER_OUTPUT_ROOT, "signal_optimization_report.md")
    write_report(context, baseline_summary, optimized_summary, plan, comparison_rows, report_path)

    print(report_path)
    print(comparison_csv)


if __name__ == "__main__":
    main()
