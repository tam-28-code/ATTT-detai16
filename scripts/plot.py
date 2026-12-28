"""Tổng hợp dữ liệu CSV bằng pandas và vẽ biểu đồ 300 DPI bằng matplotlib.

Đọc kết quả đo từ `results/benchmark/` (Máy 1), tùy chọn `results/benchmark_machine2/`
(Máy 2) và kết quả mô phỏng va chạm từ `results/nonce_collision.csv`, sau đó xuất
biểu đồ PNG 300 DPI vào thư mục `figures/`.

Hỗ trợ chế độ dữ liệu mẫu (`--use-sample`) khi chưa có file CSV thật từ `benchmark.py`.
"""

from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
# Đưa thư mục src/ vào sys.path để tái sử dụng hàm toán học trong src/nonce.py
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

# Thiết lập thư mục cache cục bộ cho matplotlib (tránh cảnh báo quyền ghi trên Windows)
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".matplotlib"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd

from nonce import tinh_xac_suat_va_cham, xuat_csv_va_cham_nonce

DPI = 300
ALGO_COLORS = {
    "AES-256-GCM": "#1565c0",
    "ChaCha20-Poly1305": "#d35400",
}
MODE_LABELS = {
    "auto": "Bật tăng tốc (auto)",
    "aes_hw_disabled": "Tắt AES-NI (aes_hw_disabled)",
}
MODE_STYLES = {
    "auto": {"linestyle": "-", "marker": "o"},
    "aes_hw_disabled": {"linestyle": "--", "marker": "s"},
}


def format_size_label(size_bytes: float) -> str:
    """Chuyển kích thước byte sang nhãn dễ đọc (1 KB, 64 KB, 1 MB, 100 MB)."""
    size = int(round(size_bytes))
    if size >= 1_000_000:
        mb = size / 1_000_000
        return f"{mb:g} MB"
    if size >= 1_000:
        kb = size / 1_000
        return f"{kb:g} KB"
    return f"{size} B"


def load_machine_label(bench_dir: Path, fallback: str) -> str:
    """Đọc tên CPU từ metadata.json (nếu có) để hiển thị trên biểu đồ."""
    meta_path = bench_dir / "metadata.json"
    if not meta_path.exists():
        return fallback
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        workers = meta.get("workers", [])
        if workers:
            cpu = workers[0].get("environment", {}).get("cpu")
            if cpu:
                # Rút gọn các cụm thừa như '(R)', '(TM)' cho gọn biểu đồ
                short_cpu = cpu.replace("(R)", "").replace("(TM)", "").strip()
                return f"{fallback} ({short_cpu})"
    except (OSError, json.JSONDecodeError, KeyError, IndexError):
        pass
    return fallback


def load_benchmark_data(bench_dir: Path) -> pd.DataFrame:
    """Đọc summary.csv (và bổ sung độ lệch chuẩn thông lượng batch từ raw.csv nếu có)."""
    summary_path = bench_dir / "summary.csv"
    df = pd.read_csv(summary_path)

    raw_path = bench_dir / "raw.csv"
    if raw_path.exists():
        raw = pd.read_csv(raw_path)
        # Thông lượng mỗi batch (MB/s thập phân) = size_bytes * 1000 / (elapsed_ns / iterations)
        raw["batch_ns"] = raw["elapsed_ns"] / raw["iterations"]
        raw["batch_tp_MB_s"] = raw["size_bytes"] * 1000.0 / raw["batch_ns"]
        tp_stats = (
            raw.groupby(["mode", "algorithm", "operation", "size_bytes"], as_index=False)[
                "batch_tp_MB_s"
            ]
            .agg(tp_mean_MB_s="mean", tp_std_MB_s="std")
        )
        tp_stats["tp_std_MB_s"] = tp_stats["tp_std_MB_s"].fillna(0.0)
        df = df.merge(tp_stats, on=["mode", "algorithm", "operation", "size_bytes"], how="left")
    else:
        # Ước lượng độ phân tán thông lượng từ CV độ trễ khi chỉ có summary.csv
        df["tp_std_MB_s"] = df["throughput_MB_s"] * (df["cv_percent"].fillna(0.0) / 100.0)

    return df.sort_values(["operation", "mode", "algorithm", "size_bytes"]).reset_index(drop=True)


def make_sample_benchmark_data(scale: float = 1.0) -> pd.DataFrame:
    """Tạo dữ liệu CSV mẫu giả lập để chạy thử plot.py khi chưa có file đo thật."""
    sizes = [1_000, 4_000, 16_000, 64_000, 256_000, 1_000_000, 4_000_000, 16_000_000, 64_000_000, 100_000_000]
    base_tp = {
        ("auto", "AES-256-GCM"): [420, 1200, 2400, 2900, 2950, 2850, 1800, 1450, 1400, 1350],
        ("aes_hw_disabled", "AES-256-GCM"): [120, 150, 170, 160, 195, 185, 170, 155, 165, 160],
        ("auto", "ChaCha20-Poly1305"): [340, 780, 1180, 1100, 1250, 1320, 950, 880, 650, 600],
        ("aes_hw_disabled", "ChaCha20-Poly1305"): [350, 800, 1200, 980, 1300, 1050, 1020, 780, 980, 900],
    }
    rows = []
    for (mode, algo), tps in base_tp.items():
        for op, op_factor in (("encrypt", 1.0), ("decrypt", 0.96)):
            for size, tp in zip(sizes, tps):
                adj_tp = tp * op_factor * scale
                median_us = (size / adj_tp)  # size_bytes / (MB/s) = microseconds
                stdev_us = median_us * 0.15
                rows.append(
                    {
                        "mode": mode,
                        "algorithm": algo,
                        "operation": op,
                        "size_bytes": size,
                        "batch_samples": 21,
                        "median_us": median_us,
                        "p95_batch_us": median_us * 1.25,
                        "min_us": median_us * 0.85,
                        "mean_us": median_us * 1.03,
                        "stdev_us": stdev_us,
                        "cv_percent": 15.0,
                        "throughput_MB_s": adj_tp,
                        "tp_std_MB_s": adj_tp * 0.12,
                    }
                )
    return pd.DataFrame(rows)


def apply_size_xticks(ax: plt.Axes, sizes: list[int]) -> None:
    """Thiết lập trục X log-scale với nhãn kích thước KB/MB rõ ràng."""
    ax.set_xscale("log")
    ax.set_xticks(sizes)
    ax.set_xticklabels([format_size_label(s) for s in sizes], rotation=35, ha="right", fontsize=8.5)
    ax.xaxis.set_minor_formatter(mticker.NullFormatter())


def plot_throughput(df: pd.DataFrame, out_path: Path, machine_label: str, is_sample: bool) -> None:
    """Biểu đồ 1: Thông lượng (MB/s) theo kích thước dữ liệu (log-scale) kèm thanh sai số."""
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.6), sharey=True, layout="constrained")
    sizes = sorted(df["size_bytes"].unique().tolist())

    for ax, (op, op_title) in zip(
        axes, (("encrypt", "Mã hóa (Encryption)"), ("decrypt", "Giải mã & Xác thực (Decryption + Verify)"))
    ):
        sub_op = df[df["operation"] == op]
        for mode in ("auto", "aes_hw_disabled"):
            for algo in ("AES-256-GCM", "ChaCha20-Poly1305"):
                part = sub_op[(sub_op["mode"] == mode) & (sub_op["algorithm"] == algo)].sort_values("size_bytes")
                if part.empty:
                    continue
                x = part["size_bytes"].to_numpy()
                y = part["throughput_MB_s"].to_numpy()
                err = part["tp_std_MB_s"].to_numpy()
                # Không để thanh sai số dưới âm (< 0 MB/s)
                yerr_lower = [min(yi, ei) for yi, ei in zip(y, err)]
                style = MODE_STYLES[mode]
                ax.errorbar(
                    x,
                    y,
                    yerr=[yerr_lower, err],
                    color=ALGO_COLORS[algo],
                    linestyle=style["linestyle"],
                    marker=style["marker"],
                    markersize=5,
                    linewidth=1.8,
                    elinewidth=1.0,
                    capsize=3,
                    alpha=0.92,
                    label=f"{algo} — {MODE_LABELS[mode]}",
                )

        apply_size_xticks(ax, sizes)
        ax.set_title(op_title, fontsize=11, fontweight="bold")
        ax.set_xlabel("Kích thước bản rõ (thang log)", fontsize=9.5)
        ax.grid(True, which="major", linestyle=":", alpha=0.45)

    axes[0].set_ylabel("Thông lượng (MB/s, thập phân)", fontsize=10)
    # Tăng nhẹ trần trục Y để chú thích không che thanh sai số
    ymin, ymax = axes[0].get_ylim()
    axes[0].set_ylim(ymin, ymax * 1.14)
    axes[1].legend(loc="upper right", fontsize=8.0, framealpha=0.94)

    prefix = "[DỮ LIỆU MẪU] " if is_sample else ""
    fig.suptitle(
        f"{prefix}So sánh thông lượng AES-256-GCM và ChaCha20-Poly1305 — {machine_label}\n"
        "(Đường: trung vị các batch; thanh sai số: ±1 độ lệch chuẩn thông lượng batch)",
        fontsize=11.5,
        fontweight="bold",
    )
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)


def plot_latency(df: pd.DataFrame, out_path: Path, machine_label: str, is_sample: bool) -> None:
    """Biểu đồ 2: Độ trễ (µs) toàn dải (1 KB – 100 MB) và phóng to gói nhỏ (1 KB – 64 KB)."""
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.2), layout="constrained")
    all_sizes = sorted(df["size_bytes"].unique().tolist())
    small_sizes = [s for s in all_sizes if s <= 64_000]

    for row, (op, op_title) in enumerate(
        (("encrypt", "Mã hóa"), ("decrypt", "Giải mã & Xác thực"))
    ):
        sub_op = df[df["operation"] == op]

        # Cột 0: Toàn dải 1 KB – 100 MB (log-log)
        ax_full = axes[row, 0]
        # Cột 1: Phóng to gói nhỏ 1 KB – 64 KB (trục Y tuyến tính µs)
        ax_small = axes[row, 1]

        for mode in ("auto", "aes_hw_disabled"):
            for algo in ("AES-256-GCM", "ChaCha20-Poly1305"):
                part = sub_op[(sub_op["mode"] == mode) & (sub_op["algorithm"] == algo)].sort_values("size_bytes")
                if part.empty:
                    continue
                style = MODE_STYLES[mode]
                label = f"{algo} — {MODE_LABELS[mode]}"

                # Toàn dải
                x_all = part["size_bytes"].to_numpy()
                y_all = part["median_us"].to_numpy()
                sd_all = part["stdev_us"].to_numpy()
                yerr_low_all = [min(yi * 0.95, ei) for yi, ei in zip(y_all, sd_all)]
                ax_full.errorbar(
                    x_all,
                    y_all,
                    yerr=[yerr_low_all, sd_all],
                    color=ALGO_COLORS[algo],
                    linestyle=style["linestyle"],
                    marker=style["marker"],
                    markersize=4.5,
                    linewidth=1.6,
                    elinewidth=0.9,
                    capsize=2.5,
                    label=label,
                )

                # Gói nhỏ <= 64 KB
                small_part = part[part["size_bytes"] <= 64_000]
                if not small_part.empty:
                    x_sm = small_part["size_bytes"].to_numpy()
                    y_sm = small_part["median_us"].to_numpy()
                    sd_sm = small_part["stdev_us"].to_numpy()
                    yerr_low_sm = [min(yi, ei) for yi, ei in zip(y_sm, sd_sm)]
                    ax_small.errorbar(
                        x_sm,
                        y_sm,
                        yerr=[yerr_low_sm, sd_sm],
                        color=ALGO_COLORS[algo],
                        linestyle=style["linestyle"],
                        marker=style["marker"],
                        markersize=5,
                        linewidth=1.7,
                        elinewidth=1.0,
                        capsize=3,
                        label=label,
                    )

        apply_size_xticks(ax_full, all_sizes)
        ax_full.set_yscale("log")
        ax_full.set_title(f"{op_title} — Toàn dải 1 KB đến 100 MB (log-log)", fontsize=10.5, fontweight="bold")
        ax_full.set_ylabel("Độ trễ trung vị (µs, thang log)", fontsize=9.5)
        ax_full.set_xlabel("Kích thước bản rõ", fontsize=9)
        ax_full.grid(True, which="both", linestyle=":", alpha=0.4)

        if small_sizes:
            apply_size_xticks(ax_small, small_sizes)
        ax_small.set_title(f"{op_title} — Phóng to gói nhỏ (1 KB – 64 KB)", fontsize=10.5, fontweight="bold")
        ax_small.set_ylabel("Độ trễ trung vị (µs)", fontsize=9.5)
        ax_small.set_xlabel("Kích thước bản rõ", fontsize=9)
        ax_small.grid(True, which="major", linestyle=":", alpha=0.45)

    axes[0, 0].legend(loc="upper left", fontsize=8, framealpha=0.92)
    axes[0, 1].legend(loc="upper left", fontsize=8, framealpha=0.92)

    prefix = "[DỮ LIỆU MẪU] " if is_sample else ""
    fig.suptitle(
        f"{prefix}Độ trễ mã hóa & giải mã AEAD (thanh sai số: ±1 SD) — {machine_label}",
        fontsize=11.8,
        fontweight="bold",
    )
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)


def plot_hw_accel_comparison(df: pd.DataFrame, out_path: Path, machine_label: str, is_sample: bool) -> None:
    """Biểu đồ 3: Tác động bật/tắt tăng tốc phần cứng (auto vs aes_hw_disabled) và hệ số tăng tốc."""
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.4), layout="constrained")
    key_sizes = [s for s in (1_000, 64_000, 1_000_000, 16_000_000, 100_000_000) if s in set(df["size_bytes"])]
    enc = df[df["operation"] == "encrypt"]

    # Panel trái: So sánh cột nhóm thông lượng mã hóa tại 5 mốc kích thước tiêu biểu
    ax_bar = axes[0]
    series = [
        ("AES-256-GCM", "auto", "AES-GCM (auto)", "#1565c0", ""),
        ("AES-256-GCM", "aes_hw_disabled", "AES-GCM (tắt AES-NI)", "#64b5f6", "//"),
        ("ChaCha20-Poly1305", "auto", "ChaCha20 (auto)", "#d35400", ""),
        ("ChaCha20-Poly1305", "aes_hw_disabled", "ChaCha20 (tắt AES-NI)", "#f5b041", "//"),
    ]
    bar_width = 0.2
    positions = list(range(len(key_sizes)))

    y_offset = float(enc["throughput_MB_s"].max()) * 0.015
    for idx, (algo, mode, label, color, hatch) in enumerate(series):
        sub = enc[(enc["algorithm"] == algo) & (enc["mode"] == mode)].set_index("size_bytes")
        vals = [float(sub.loc[s, "throughput_MB_s"]) if s in sub.index else 0.0 for s in key_sizes]
        xs = [p + (idx - 1.5) * bar_width for p in positions]
        bars = ax_bar.bar(xs, vals, width=bar_width, color=color, hatch=hatch, edgecolor="#333333", linewidth=0.5, label=label)
        for bar, val in zip(bars, vals):
            ax_bar.text(
                bar.get_x() + bar.get_width() / 2,
                val + y_offset,
                f"{val:.0f}",
                ha="center",
                va="bottom",
                fontsize=6.8,
                rotation=90,
            )

    ax_bar.set_xticks(positions)
    ax_bar.set_xticklabels([format_size_label(s) for s in key_sizes], fontsize=9)
    ax_bar.set_ylabel("Thông lượng mã hóa (MB/s)", fontsize=9.5)
    ax_bar.set_xlabel("Kích thước bản rõ", fontsize=9.5)
    ax_bar.set_title("Thông lượng mã hóa: Bật vs Tắt tăng tốc AES-NI", fontsize=10.5, fontweight="bold")
    ax_bar.set_ylim(0, enc["throughput_MB_s"].max() * 1.2)
    ax_bar.grid(True, axis="y", linestyle=":", alpha=0.45)
    ax_bar.legend(loc="upper right", fontsize=8, framealpha=0.92)

    # Panel phải: Hệ số tăng tốc (throughput auto / throughput aes_hw_disabled)
    ax_ratio = axes[1]
    all_sizes = sorted(df["size_bytes"].unique().tolist())
    for op, ls in (("encrypt", "-"), ("decrypt", "--")):
        sub_op = df[df["operation"] == op]
        op_name = "Mã hóa" if op == "encrypt" else "Giải mã"
        for algo in ("AES-256-GCM", "ChaCha20-Poly1305"):
            auto_s = sub_op[(sub_op["algorithm"] == algo) & (sub_op["mode"] == "auto")].set_index("size_bytes")["throughput_MB_s"]
            dis_s = sub_op[(sub_op["algorithm"] == algo) & (sub_op["mode"] == "aes_hw_disabled")].set_index("size_bytes")["throughput_MB_s"]
            common = sorted(set(auto_s.index) & set(dis_s.index))
            if not common:
                continue
            ratios = [float(auto_s.loc[s] / dis_s.loc[s]) for s in common]
            ax_ratio.plot(
                common,
                ratios,
                color=ALGO_COLORS[algo],
                linestyle=ls,
                marker="o" if op == "encrypt" else "^",
                markersize=5,
                linewidth=1.7,
                label=f"{algo} ({op_name})",
            )

    ax_ratio.axhline(1.0, color="#555555", linestyle=":", linewidth=1.1, label="Tỷ số 1.0x (không đổi)")
    apply_size_xticks(ax_ratio, all_sizes)
    ax_ratio.set_ylabel("Hệ số tăng tốc (auto / aes_hw_disabled)", fontsize=9.5)
    ax_ratio.set_xlabel("Kích thước bản rõ (thang log)", fontsize=9.5)
    ax_ratio.set_title("Mức độ phụ thuộc phần cứng AES-NI / PCLMULQDQ", fontsize=10.5, fontweight="bold")
    ax_ratio.grid(True, which="major", linestyle=":", alpha=0.45)
    ax_ratio.legend(loc="upper right", fontsize=8, framealpha=0.92)

    prefix = "[DỮ LIỆU MẪU] " if is_sample else ""
    fig.suptitle(
        f"{prefix}So sánh hiệu năng khi bật và tắt tăng tốc phần cứng — {machine_label}",
        fontsize=11.5,
        fontweight="bold",
    )
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)


def plot_machine_comparison(
    df1: pd.DataFrame,
    df2: pd.DataFrame,
    label1: str,
    label2: str,
    out_path: Path,
    is_sample_m2: bool,
) -> None:
    """Biểu đồ 4 (khi có dữ liệu Máy 2): So sánh trực tiếp Máy 1 vs Máy 2."""
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.4), sharey=True, layout="constrained")
    sizes = sorted(set(df1["size_bytes"]) & set(df2["size_bytes"]))

    for ax, (mode, mode_title) in zip(
        axes, (("auto", "Chế độ bật tăng tốc (auto)"), ("aes_hw_disabled", "Chế độ tắt AES-NI (aes_hw_disabled)"))
    ):
        for algo in ("AES-256-GCM", "ChaCha20-Poly1305"):
            for df_m, m_name, ls, mk in (
                (df1, label1, "-", "o"),
                (df2, label2, "--", "^"),
            ):
                part = df_m[
                    (df_m["operation"] == "encrypt")
                    & (df_m["mode"] == mode)
                    & (df_m["algorithm"] == algo)
                ].sort_values("size_bytes")
                if part.empty:
                    continue
                ax.plot(
                    part["size_bytes"],
                    part["throughput_MB_s"],
                    color=ALGO_COLORS[algo],
                    linestyle=ls,
                    marker=mk,
                    markersize=5,
                    linewidth=1.8,
                    label=f"{algo} — {m_name}",
                )

        apply_size_xticks(ax, sizes)
        ax.set_title(mode_title, fontsize=10.5, fontweight="bold")
        ax.set_xlabel("Kích thước bản rõ (thang log)", fontsize=9.5)
        ax.grid(True, which="major", linestyle=":", alpha=0.45)

    axes[0].set_ylabel("Thông lượng mã hóa (MB/s)", fontsize=10)
    ymin, ymax = axes[0].get_ylim()
    axes[0].set_ylim(ymin, ymax * 1.24)
    axes[0].legend(loc="upper right", fontsize=7.6, framealpha=0.94)
    axes[1].legend(loc="upper right", fontsize=7.6, framealpha=0.94)

    prefix = "[MÁY 2: DỮ LIỆU MẪU] " if is_sample_m2 else ""
    fig.suptitle(
        f"{prefix}So sánh thông lượng mã hóa giữa {label1} và {label2}",
        fontsize=11.3,
        fontweight="bold",
    )
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)


def plot_nonce_collision(csv_path: Path, out_path: Path) -> None:
    """Biểu đồ 5: Xác suất va chạm nonce ngẫu nhiên (Thực nghiệm thu nhỏ & Lý thuyết 96-bit)."""
    df = pd.read_csv(csv_path)
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.4), layout="constrained")

    # Panel trái: Mô phỏng thực nghiệm vs đường cong lý thuyết (16-bit, 20-bit, 24-bit)
    ax_sim = axes[0]
    bit_colors = {16: "#1565c0", 20: "#2e7d32", 24: "#c62828"}
    for bits, color in bit_colors.items():
        part = df[df["bit_length"] == bits].sort_values("num_messages")
        if part.empty:
            continue
        q_min = max(1, int(part["num_messages"].min() * 0.7))
        q_max = int(part["num_messages"].max() * 1.15)
        # Vẽ đường cong lý thuyết mịn trên thang log
        qs = [int(round(10 ** (math.log10(q_min) + i * (math.log10(q_max) - math.log10(q_min)) / 120))) for i in range(121)]
        ys = [tinh_xac_suat_va_cham(q, bit_length=bits) for q in qs]
        ax_sim.plot(qs, ys, color=color, linewidth=1.7, label=f"Lý thuyết {bits}-bit")
        ax_sim.scatter(
            part["num_messages"],
            part["empirical_prob"],
            color=color,
            edgecolor="white",
            linewidth=0.6,
            s=48,
            zorder=5,
            label=f"Mô phỏng {bits}-bit ({int(part['trials'].iloc[0])} lượt)",
        )

    ax_sim.set_xscale("log")
    ax_sim.set_ylim(-0.03, 1.05)
    ax_sim.set_xlabel("Số lượng thông điệp mã hóa trên 1 khóa (q, thang log)", fontsize=9.5)
    ax_sim.set_ylabel("Xác suất xảy ra ít nhất 1 va chạm", fontsize=9.5)
    ax_sim.set_title("Đối chiếu mô phỏng & lý thuyết (không gian thu nhỏ, seed=42)", fontsize=10.3, fontweight="bold")
    ax_sim.grid(True, which="both", linestyle=":", alpha=0.45)
    ax_sim.legend(loc="upper left", fontsize=7.8, framealpha=0.94, ncol=1)

    # Panel phải: Đường cong lý thuyết cho không gian chuẩn 96-bit
    ax_96 = axes[1]
    exponents = [e * 0.5 for e in range(32, 101)]  # 2^16 đến 2^50
    probs_96 = [tinh_xac_suat_va_cham(int(round(2**e)), bit_length=96) for e in exponents]
    ax_96.plot(exponents, probs_96, color="#6a1b9a", linewidth=2.2, label="Lý thuyết nonce 96-bit")

    # Đánh dấu 2 mốc chuẩn quan trọng
    p_nist = tinh_xac_suat_va_cham(1 << 32, bit_length=96)
    p_bday = tinh_xac_suat_va_cham(1 << 48, bit_length=96)
    mantissa, exp10 = f"{p_nist:.2e}".split("e")

    ax_96.axvline(32, color="#2e7d32", linestyle="--", linewidth=1.2)
    ax_96.scatter([32], [p_nist], color="#2e7d32", s=55, zorder=6)
    ax_96.annotate(
        f"Ngưỡng NIST SP 800-38D\n$q = 2^{{32}}$ ($P \\approx {mantissa} \\times 10^{{{int(exp10)}}}$)",
        xy=(32, p_nist),
        xytext=(17.5, 1e-6),
        fontsize=8.2,
        bbox={"boxstyle": "round,pad=0.3", "facecolor": "#e8f5e9", "edgecolor": "#2e7d32"},
        arrowprops={"arrowstyle": "->", "color": "#2e7d32", "lw": 1.1},
    )

    ax_96.axvline(48, color="#c62828", linestyle="--", linewidth=1.2)
    ax_96.scatter([48], [p_bday], color="#c62828", s=55, zorder=6)
    ax_96.annotate(
        f"Ngưỡng ngày sinh\n$q = 2^{{48}}$ ($P \\approx {p_bday*100:.1f}\\%$)",
        xy=(48, p_bday),
        xytext=(35.5, 5e-2),
        fontsize=8.2,
        bbox={"boxstyle": "round,pad=0.3", "facecolor": "#ffebee", "edgecolor": "#c62828"},
        arrowprops={"arrowstyle": "->", "color": "#c62828", "lw": 1.1},
    )

    ax_96.set_yscale("log")
    ax_96.set_xlim(16, 50.5)
    ax_96.set_ylim(1e-20, 2.0)
    xticks_96 = [16, 20, 24, 28, 32, 36, 40, 44, 48]
    ax_96.set_xticks(xticks_96)
    ax_96.set_xticklabels([f"$2^{{{k}}}$" for k in xticks_96], fontsize=8.8)
    ax_96.set_xlabel("Số lượng thông điệp trên 1 khóa (q)", fontsize=9.5)
    ax_96.set_ylabel("Xác suất va chạm (thang log)", fontsize=9.5)
    ax_96.set_title("Xác suất va chạm lý thuyết với Nonce chuẩn 96-bit", fontsize=10.3, fontweight="bold")
    ax_96.grid(True, which="both", linestyle=":", alpha=0.45)
    ax_96.legend(loc="lower right", fontsize=8.5, framealpha=0.92)

    fig.suptitle(
        "Phân tích xác suất va chạm Nonce ngẫu nhiên theo bài toán ngày sinh",
        fontsize=11.5,
        fontweight="bold",
    )
    fig.savefig(out_path, dpi=DPI)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Vẽ biểu đồ 300 DPI từ dữ liệu CSV trong results/.")
    parser.add_argument(
        "--machine1-dir",
        type=Path,
        default=ROOT / "results" / "benchmark",
        help="Thư mục kết quả benchmark Máy 1 (mặc định: results/benchmark).",
    )
    parser.add_argument(
        "--machine2-dir",
        type=Path,
        default=ROOT / "results" / "benchmark_machine2",
        help="Thư mục kết quả benchmark Máy 2 (mặc định: results/benchmark_machine2).",
    )
    parser.add_argument(
        "--collision-csv",
        type=Path,
        default=ROOT / "results" / "nonce_collision.csv",
        help="Đường dẫn file CSV mô phỏng va chạm nonce.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "figures",
        help="Thư mục xuất biểu đồ PNG 300 DPI (mặc định: figures).",
    )
    parser.add_argument(
        "--use-sample",
        action="store_true",
        help="Chạy thử với dữ liệu CSV mẫu giả lập (gắn nhãn rõ [DỮ LIỆU MẪU]).",
    )
    args = parser.parse_args(argv)

    args.output_dir.mkdir(parents=True, exist_ok=True)

    # 1. Nạp dữ liệu benchmark Máy 1 (hoặc dữ liệu mẫu nếu chưa có / bật --use-sample)
    if args.use_sample or not (args.machine1_dir / "summary.csv").exists():
        is_sample = True
        df1 = make_sample_benchmark_data(scale=1.0)
        label1 = "Máy 1 (Dữ liệu mẫu)"
        print("[Cảnh báo] Đang dùng dữ liệu benchmark MẪU giả lập (không dùng số liệu này cho báo cáo thật).")
    else:
        is_sample = False
        df1 = load_benchmark_data(args.machine1_dir)
        label1 = load_machine_label(args.machine1_dir, "Máy 1")

    # 2. Vẽ 3 biểu đồ hiệu năng cốt lõi
    out_tp = args.output_dir / "throughput_by_size.png"
    out_lat = args.output_dir / "latency_by_size.png"
    out_hw = args.output_dir / "hw_accel_comparison.png"
    plot_throughput(df1, out_tp, label1, is_sample)
    plot_latency(df1, out_lat, label1, is_sample)
    plot_hw_accel_comparison(df1, out_hw, label1, is_sample)
    generated = [out_tp, out_lat, out_hw]

    # 3. Nếu có kết quả Máy 2 (hoặc đang chạy chế độ --use-sample), vẽ biểu đồ so sánh 2 máy
    out_m2 = args.output_dir / "machine_comparison.png"
    if (args.machine2_dir / "summary.csv").exists() and not args.use_sample:
        df2 = load_benchmark_data(args.machine2_dir)
        label2 = load_machine_label(args.machine2_dir, "Máy 2")
        plot_machine_comparison(df1, df2, label1, label2, out_m2, is_sample_m2=False)
        generated.append(out_m2)
    elif args.use_sample:
        df2 = make_sample_benchmark_data(scale=0.88)
        plot_machine_comparison(df1, df2, label1, "Máy 2 (Dữ liệu mẫu)", out_m2, is_sample_m2=True)
        generated.append(out_m2)
    else:
        print(
            f"[Thông tin] Chưa thấy dữ liệu Máy 2 tại {args.machine2_dir / 'summary.csv'}. "
            "Sau khi chạy benchmark Máy 2, chạy lại scripts/plot.py để tự động vẽ machine_comparison.png."
        )

    # 4. Vẽ biểu đồ xác suất va chạm nonce (tự sinh CSV nếu chưa tồn tại)
    if not args.collision_csv.exists():
        xuat_csv_va_cham_nonce(args.collision_csv, seed=42)
    out_col = args.output_dir / "nonce_collision.png"
    plot_nonce_collision(args.collision_csv, out_col)
    generated.append(out_col)

    print("Đã xuất thành công các biểu đồ 300 DPI:")
    for path in generated:
        print(f"  - {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
