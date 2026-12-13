from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

WORK_DIR = Path(__file__).resolve().parent
AUDIT_PATH = WORK_DIR / "audit_final" / "bundle_recount_final.json"
OUT_DIR = WORK_DIR / "diagrams" / "final"


def _setup_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10.5,
            "axes.unicode_minus": False,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )


def _plot_rq1(rq1: dict[str, Any]) -> None:
    arms = rq1["arms"]
    keys = ["agent_llm_hybrid", "agent_llm_vision_first", "agent_llm_semantic"]
    labels = ["Hybrid\n(DOM + Leo thang ảnh)", "Vision-First\n(Ảnh SoM mọi bước)", "Semantic\n(Chỉ DOM)"]
    x = np.arange(len(keys))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.6))

    prod_rates = [arms[k]["product_pass_rate"] * 100.0 for k in keys]
    orc_rates = [arms[k]["oracle_success_rate"] * 100.0 for k in keys]
    b1 = ax1.bar(x - 0.18, prod_rates, width=0.34, label="Sản phẩm đạt (%)", color="#2b6cb0")
    b2 = ax1.bar(x + 0.18, orc_rates, width=0.34, label="Oracle thành công (%)", color="#38a169")
    ax1.bar_label(b1, fmt="%.1f%%", padding=3, fontsize=8.5)
    ax1.bar_label(b2, fmt="%.1f%%", padding=3, fontsize=8.5)
    ax1.set_xticks(x, labels, fontsize=9)
    ax1.set_ylim(0, 70)
    ax1.set_ylabel("Tỉ lệ trên 60 slot mỗi nhánh (%)")
    ax1.set_title("(a) Chất lượng hoàn thành (n = 180 slot)")
    ax1.legend(loc="upper right", fontsize=8.5)
    ax1.grid(axis="y", alpha=0.25)
    ax1.set_axisbelow(True)

    wall_means = [arms[k]["wall_time_mean_s"] for k in keys]
    img_calls = [arms[k]["image_calls"] for k in keys]
    costs = [arms[k]["cost_usd_total"] for k in keys]

    ax2_twin = ax2.twinx()
    ax2_twin.spines["top"].set_visible(False)
    bars_wall = ax2.bar(x - 0.18, wall_means, width=0.34, label="Thời gian TB/slot (s)", color="#4a5568")
    bars_img = ax2_twin.bar(x + 0.18, img_calls, width=0.34, label="Tổng lượt gọi ảnh", color="#dd6b20")
    ax2.bar_label(bars_wall, fmt="%.1fs", padding=3, fontsize=8.5)
    ax2_twin.bar_label(bars_img, fmt="%d", padding=3, fontsize=8.5)
    ax2.set_xticks(x, labels, fontsize=9)
    ax2.set_ylim(0, max(wall_means) * 1.28)
    ax2_twin.set_ylim(0, max(max(img_calls) * 1.25, 10))
    ax2.set_ylabel("Thời gian thực thi TB / slot (giây)")
    ax2_twin.set_ylabel("Tổng lượt gọi ảnh trên 60 slot")
    ax2.set_title("(b) Hiệu năng thời gian & số lượt gọi ảnh")
    ax2.grid(axis="y", alpha=0.25)
    ax2.set_axisbelow(True)
    handles1, labels1 = ax2.get_legend_handles_labels()
    handles2, labels2 = ax2_twin.get_legend_handles_labels()
    ax2.legend(handles1 + handles2, labels1 + labels2, loc="upper right", fontsize=8.5)

    note = (
        f"Cùng LLM opencode_go:deepseek-v4.1-flash (12 ca x 5 lượt lặp x 3 nhánh = 180 slot). "
        f"Tổng chi phí: Hybrid ${costs[0]:.4f}, Vision-First ${costs[1]:.4f}, Semantic ${costs[2]:.4f}."
    )
    fig.text(0.5, 0.015, note, ha="center", fontsize=8.5, color="#333333")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(OUT_DIR / "h3_rq1_final.png", dpi=300)
    plt.close(fig)


def _plot_rq2(rq2: dict[str, Any]) -> None:
    arms = rq2["arms"]
    keys = ["decision_cascade", "heuristic_ranker", "healing_llm", "strict_replay"]
    arm_labels = ["Decision\nCascade", "Heuristic\nRanker", "Healing\nLLM", "Strict\nReplay"]
    groups = ["benign", "ambiguous", "business_bug", "temporal"]
    group_labels = [
        "Đột biến lành tính\n(5 biến thể)",
        "Gây nhầm / Trùng tên\n(4 biến thể)",
        "Lỗi nghiệp vụ\n(6 biến thể)",
        "Trễ / Bất đồng bộ\n(2 biến thể)",
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.7))

    x = np.arange(len(keys))
    for dx, metric, label, color in (
        (-0.26, "correct_heals", "Phục hồi đúng", "#2f855a"),
        (0.0, "refusals", "Từ chối an toàn", "#d69e2e"),
        (0.26, "false_heals", "Phục hồi sai", "#c53030"),
    ):
        vals = [arms[k]["healing"][metric] for k in keys]
        bars = ax1.bar(x + dx, vals, width=0.25, label=label, color=color)
        ax1.bar_label(bars, padding=2, fontsize=8)
    ax1.set_xticks(x, arm_labels, fontsize=9)
    ax1.set_ylim(0, max(arms[k]["healing"]["attempts"] for k in keys) * 1.1)
    ax1.set_ylabel("Số lượt thử phục hồi (68 slot/nhánh)")
    ax1.set_title("(a) Kết quả phục hồi theo từng nhánh (n = 272 slot)")
    ax1.legend(loc="upper right", fontsize=8.5)
    ax1.grid(axis="y", alpha=0.25)
    ax1.set_axisbelow(True)

    matrix = np.zeros((len(keys), len(groups)))
    for i, k in enumerate(keys):
        for j, g in enumerate(groups):
            entry = arms[k]["by_mutation_group"].get(g)
            if entry and entry["slots"] > 0:
                matrix[i, j] = (entry["oracle_true"] / entry["slots"]) * 100.0
    im = ax2.imshow(matrix, cmap="YlGnBu", vmin=0, vmax=100, aspect="auto")
    ax2.set_xticks(np.arange(len(groups)), group_labels, fontsize=8.5)
    ax2.set_yticks(np.arange(len(keys)), [lbl.replace("\n", " ") for lbl in arm_labels], fontsize=9)
    ax2.set_title("(b) Tỉ lệ Oracle đúng (%) theo 4 nhóm đột biến")
    for i in range(len(keys)):
        for j in range(len(groups)):
            val = matrix[i, j]
            text_color = "white" if val >= 55 else "#1a202c"
            ax2.text(j, i, f"{val:.1f}%", ha="center", va="center", color=text_color, fontsize=9, fontweight="bold")
    cbar = fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.04)
    cbar.set_label("Oracle thành công (%)", fontsize=8.5)

    note = (
        "17 biến thể x 4 lượt lặp x 4 nhánh = 272 slot trên taskboard, shopflow, canvasdesk. "
        "False pass = 0/272 trên cả 4 nhánh."
    )
    fig.text(0.5, 0.015, note, ha="center", fontsize=8.5, color="#333333")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(OUT_DIR / "h3_rq2_final.png", dpi=300)
    plt.close(fig)


def _plot_rq3(rq3: dict[str, Any]) -> None:
    arms = rq3["arms"]
    keys = ["healing_replay", "strict_replay", "static_baseline", "cascade_agent", "llm_agent"]
    labels = ["Healing\nReplay", "Strict\nReplay", "Static\nBaseline", "Cascade\nAgent", "LLM\nAgent"]
    x = np.arange(len(keys))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.7))

    orc = [arms[k]["oracle_success_rate"] * 100.0 for k in keys]
    prod = [arms[k]["product_pass_rate"] * 100.0 for k in keys]
    b1 = ax1.bar(x - 0.18, orc, width=0.34, label="Oracle thành công (%)", color="#38a169")
    b2 = ax1.bar(x + 0.18, prod, width=0.34, label="Sản phẩm đạt (%)", color="#2b6cb0")
    ax1.bar_label(b1, fmt="%.1f%%", padding=3, fontsize=8)
    ax1.bar_label(b2, fmt="%.1f%%", padding=3, fontsize=8)
    ax1.set_xticks(x, labels, fontsize=9)
    ax1.set_ylim(0, 112)
    ax1.set_ylabel("Tỉ lệ trên 45 slot mỗi nhánh (%)")
    ax1.set_title("(a) Oracle vs Sản phẩm đạt (n = 225 slot)")
    ax1.legend(loc="upper right", fontsize=8.5)
    ax1.grid(axis="y", alpha=0.25)
    ax1.set_axisbelow(True)

    n_runs = np.arange(1, 51)
    authoring_cost = arms["cascade_agent"]["cost_usd_mean"]
    palette = {
        "llm_agent": ("#c53030", "LLM Agent (thuần)"),
        "cascade_agent": ("#dd6b20", "Cascade Agent (Jev+LLM)"),
        "healing_replay": ("#2f855a", "Healing Replay (1 lần author + N replay)"),
        "strict_replay": ("#2b6cb0", "Strict Replay (1 lần author + N replay)"),
        "static_baseline": ("#718096", "Static Baseline (0 chi phí mô hình)"),
    }
    for k, (color, label) in palette.items():
        per_run = arms[k]["cost_usd_mean"]
        if k in ("healing_replay", "strict_replay"):
            curve = authoring_cost + per_run * n_runs
        else:
            curve = per_run * n_runs
        ax2.plot(n_runs, curve, label=label, color=color, linewidth=2.0)
    ax2.set_xlabel("Số chu kỳ hồi quy N (lượt chạy / ca)")
    ax2.set_ylabel("Chi phí mô hình tích lũy ước tính (USD / ca)")
    ax2.set_title("(b) Chi phí tích lũy theo chu kỳ hồi quy N = 1..50")
    ax2.legend(loc="upper left", fontsize=8)
    ax2.grid(alpha=0.25)

    fp_static = arms["static_baseline"]["false_passes"]
    note = (
        f"9 ca x 5 lượt lặp x 5 nhánh = 225 slot. Static Baseline ghi nhận {fp_static}/45 false pass; "
        f"Cascade Agent leo thang {arms['cascade_agent']['cascade_escalation_rate'] * 100:.1f}% bước sang LLM."
    )
    fig.text(0.5, 0.015, note, ha="center", fontsize=8.5, color="#333333")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(OUT_DIR / "h3_rq3_final.png", dpi=300)
    plt.close(fig)


def _plot_calibration(cal: dict[str, Any]) -> None:
    rankers = ["heuristic", "llm", "cascade"]
    labels = ["Heuristic\n(Similo đa thuộc tính)", "Generative LLM\n(deepseek-v4.1-flash)", "Decision Cascade\n(gemini-decision-1)"]
    x = np.arange(len(rankers))

    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    correct = [cal[r]["winner"]["correct_heals"] for r in rankers]
    refusals = [cal[r]["winner"]["refusals"] for r in rankers]
    false_h = [cal[r]["winner"]["false_heals"] for r in rankers]
    bounds = [cal[r]["winner"]["cluster_bound_upper"] for r in rankers]

    b1 = ax.bar(x - 0.25, correct, width=0.24, label="Phục hồi đúng (mục tiêu = 3)", color="#2f855a")
    b2 = ax.bar(x, refusals, width=0.24, label="Từ chối an toàn (mục tiêu = 3)", color="#d69e2e")
    b3 = ax.bar(x + 0.25, false_h, width=0.24, label="Phục hồi sai (mục tiêu = 0)", color="#c53030")
    ax.bar_label(b1, padding=2, fontsize=9)
    ax.bar_label(b2, padding=2, fontsize=9)
    ax.bar_label(b3, padding=2, fontsize=9)
    ax.set_xticks(x, labels, fontsize=9.5)
    ax.set_ylim(0, 4.4)
    ax.set_ylabel("Số đơn vị hiệu chuẩn độc lập (n = 6 family)")
    ax.set_title("Hiệu chuẩn độc lập 3 bộ xếp hạng phục hồi (opencode_go + google_gemini_decision)")
    ax.legend(loc="upper right", fontsize=8.5)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)

    note = (
        f"Tất cả 3 ranker đạt 3/3 phục hồi đúng, 3/3 từ chối trên ca mơ hồ, 0 phục hồi sai "
        f"(Clopper-Pearson upper bound = {bounds[0]:.3f} > 0,01 trên 6 family độc lập -> giữ trạng thái provisional)."
    )
    fig.text(0.5, 0.015, note, ha="center", fontsize=8.5, color="#333333")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(OUT_DIR / "h3_calibration_final.png", dpi=300)
    plt.close(fig)


def main() -> int:
    _setup_style()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    _plot_rq1(data["rq1"])
    _plot_rq2(data["rq2"])
    _plot_rq3(data["rq3"])
    _plot_calibration(data["calibration"])
    generated = sorted(path.name for path in OUT_DIR.glob("*.png"))
    print(json.dumps({"out_dir": str(OUT_DIR), "charts": generated}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
