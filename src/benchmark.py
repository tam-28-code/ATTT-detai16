"""Measure AEAD performance; run as ``python src/benchmark.py --help``.

Keep cryptography imports inside the worker: OpenSSL reads CPU capability
overrides during initialization, so each mode needs a fresh interpreter.
"""

import argparse
import csv
import gc
import itertools
import json
import math
import os
from pathlib import Path
import platform
import re
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone


DEFAULT_SIZES = "1KB,4KB,16KB,64KB,256KB,1MB,4MB,16MB,64MB,100MB"
MODES = ("auto", "aes_hw_disabled")
# LV0: AES-NI (57), PCLMULQDQ (33); LV1: VAES (41), VPCLMULQDQ (42).
# Preserve the other logical vectors on OpenSSL >= 3.5 as well.
AES_CAP_MASK = "~0x200000200000000:~0x60000000000:~0x0:~0x0:~0x0"
AAD = b"ATTT-detai16:performance:v1:0001"  # Fixed, authenticated metadata.
ROOT = Path(__file__).resolve().parents[1]


def parse_size(value):
    match = re.fullmatch(r"\s*(\d+)\s*(B|KB|MB|KiB|MiB)?\s*", value, re.I)
    if not match:
        raise argparse.ArgumentTypeError(f"Invalid size: {value!r}; e.g. 1KB, 100MB")
    units = {"b": 1, "kb": 1000, "mb": 1000000, "kib": 1024, "mib": 1048576}
    size = int(match[1]) * units[(match[2] or "B").lower()]
    if not 1 <= size <= 100 * 1048576:
        raise argparse.ArgumentTypeError("Size must be between 1 B and 100 MiB")
    return size


def worker_environment(mode, machine=None):
    if mode not in MODES:
        raise ValueError(f"Unknown mode: {mode}")
    machine = (machine or platform.machine()).lower()
    if mode == "aes_hw_disabled" and machine not in {"amd64", "x86_64", "x86", "i386", "i686"}:
        raise ValueError("aes_hw_disabled requires x86/x64; use --modes auto on this CPU")
    env = os.environ.copy()
    # Remove inherited masks so 'auto' really uses normal CPU detection.
    env.pop("OPENSSL_ia32cap", None)
    if mode == "aes_hw_disabled":
        env["OPENSSL_ia32cap"] = AES_CAP_MASK
    return env


def environment_info():
    import cryptography
    from cryptography.hazmat.backends.openssl.backend import backend

    cpu = platform.processor()
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
                cpu = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
        except OSError:
            pass
    return {
        "python": platform.python_version(), "platform": platform.platform(),
        "machine": platform.machine(), "cpu": cpu, "logical_cpus": os.cpu_count(),
        "cryptography": cryptography.__version__, "openssl": backend.openssl_version_text(),
        "openssl_ia32cap": os.environ.get("OPENSSL_ia32cap"),
        "openssl_conf": os.environ.get("OPENSSL_CONF"),
        "openssl_modules": os.environ.get("OPENSSL_MODULES"),
        "timer": "perf_counter_ns", "timer_resolution_s": time.get_clock_info("perf_counter").resolution,
    }


def benchmark_case(factory, size, operation, samples, warmup, target_ms):
    """Return batch timings, checking outputs outside every timed batch.

    A fresh random 256-bit key is used per case. Encryption nonces are unique
    across setup, warm-up, calibration and samples, without timing their creation.
    Repeated decryption of one authenticated ciphertext does not reuse encryption
    nonces. Input/output allocation inside the AEAD API remains part of timing.
    """
    cipher = factory(os.urandom(32))
    plaintext = b"\xa5" * size
    counter = itertools.count()

    def next_nonce():
        return next(counter).to_bytes(12, "big")

    nonce = next_nonce()
    ciphertext = cipher.encrypt(nonce, plaintext, AAD)
    if len(ciphertext) != size + 16 or cipher.decrypt(nonce, ciphertext, AAD) != plaintext:
        raise RuntimeError("AEAD round-trip failed before measurement")
    method = cipher.encrypt if operation == "encrypt" else cipher.decrypt
    payload = plaintext if operation == "encrypt" else ciphertext

    def batch(count):
        nonces = [next_nonce() for _ in range(count)] if operation == "encrypt" else [nonce] * count
        start = time.perf_counter_ns()
        for current_nonce in nonces:
            result = method(current_nonce, payload, AAD)
        elapsed = max(1, time.perf_counter_ns() - start)
        if operation == "encrypt":
            valid = len(result) == size + 16 and cipher.decrypt(nonces[-1], result, AAD) == plaintext
        else:
            valid = result == plaintext
        if not valid:
            raise RuntimeError("AEAD output check failed after measurement")
        return elapsed

    was_enabled = gc.isenabled()
    gc.disable()
    try:
        for _ in range(warmup):
            batch(1)
        calibration_ns = batch(1)
        # Bound loop overhead and work per batch; never retain a batch of 100 MB outputs.
        max_batch = max(1, min(4096, 128_000_000 // size))
        iterations = max(1, min(max_batch, math.ceil(target_ms * 1e6 / calibration_ns)))
        return [{"sample": i + 1, "iterations": iterations, "elapsed_ns": batch(iterations)}
                for i in range(samples)]
    finally:
        if was_enabled:
            gc.enable()


def run_worker(config):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305

    info = environment_info()
    rows = []
    algorithms = [("AES-256-GCM", AESGCM), ("ChaCha20-Poly1305", ChaCha20Poly1305)]
    if config["run"] % 2 == 0:
        algorithms.reverse()
    for size in config["sizes"]:
        for name, factory in algorithms:
            for operation in ("encrypt", "decrypt"):
                timings = benchmark_case(factory, size, operation, config["samples"],
                                         config["warmup"], config["target_ms"])
                rows.extend({"run": config["run"], "mode": config["mode"], "algorithm": name,
                             "operation": operation, "size_bytes": size, **row} for row in timings)
        print(f"run={config['run']} mode={config['mode']} size={size} B: OK", file=sys.stderr, flush=True)
    return {"run": config["run"], "mode": config["mode"], "environment": info, "rows": rows}


def percentile(values, fraction):
    ordered = sorted(values)
    index = (len(ordered) - 1) * fraction
    lower = math.floor(index)
    upper = math.ceil(index)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (index - lower)


def summarize(rows):
    groups = {}
    for row in rows:
        key = tuple(row[field] for field in ("mode", "algorithm", "operation", "size_bytes"))
        groups.setdefault(key, []).append(row["elapsed_ns"] / row["iterations"])
    summary = []
    for (mode, algorithm, operation, size), values in sorted(groups.items()):
        median = statistics.median(values)
        mean = statistics.mean(values)
        stdev = statistics.stdev(values) if len(values) > 1 else 0.0
        summary.append({
            "mode": mode, "algorithm": algorithm, "operation": operation, "size_bytes": size,
            "batch_samples": len(values), "median_us": median / 1000,
            "p95_batch_us": percentile(values, 0.95) / 1000, "min_us": min(values) / 1000,
            "mean_us": mean / 1000, "stdev_us": stdev / 1000,
            "cv_percent": stdev / mean * 100, "throughput_MB_s": size * 1000 / median,
        })
    return summary


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_results(output, metadata, rows, summary):
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "raw.csv", rows)
    write_csv(output / "summary.csv", summary)
    (output / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# Kết quả đo hiệu năng AEAD", "", f"Bắt đầu (UTC): {metadata['started_utc']}", "",
             "Đơn vị thập phân: 1 KB = 1.000 B; 1 MB = 1.000.000 B.",
             "Thông lượng = kích thước bản rõ / trung vị thời gian mỗi thao tác.",
             "Độ trễ là trung vị của thời gian trung bình mỗi thao tác trong batch.",
             "P95 trong CSV là phân vị các trung bình batch, không phải P95 độ trễ từng yêu cầu.", "",
             "`auto`: OpenSSL tự chọn tối ưu theo CPU; `aes_hw_disabled`: che AES-NI/PCLMULQDQ/VAES/VPCLMULQDQ.",
             "Không đo trực tiếp lệnh CPU đã thực thi. SIMD khác vẫn được giữ nguyên.", ""]
    for operation in ("encrypt", "decrypt"):
        lines.extend([f"## {'Mã hóa' if operation == 'encrypt' else 'Giải mã và xác thực'}", "",
                      "| Chế độ | Thuật toán | Bản rõ (B) | MB/s | Độ trễ (µs) | CV (%) |",
                      "|---|---|---:|---:|---:|---:|"])
        for row in summary:
            if row["operation"] == operation:
                lines.append(f"| {row['mode']} | {row['algorithm']} | {row['size_bytes']} | "
                             f"{row['throughput_MB_s']:.2f} | {row['median_us']:.3f} | {row['cv_percent']:.1f} |")
        lines.append("")
    (output / "summary.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def plot_results(output, summary):
    # Stay inside the benchmark module; plot.py belongs to the nonce assignment.
    os.environ.setdefault("MPLCONFIGDIR", str(output / ".matplotlib"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(2, 2, figsize=(13, 9), layout="constrained")
    for col, operation in enumerate(("encrypt", "decrypt")):
        for mode in MODES:
            for algorithm, color in (("AES-256-GCM", "#1565c0"), ("ChaCha20-Poly1305", "#d35400")):
                subset = sorted((r for r in summary if r["operation"] == operation and
                                 r["mode"] == mode and r["algorithm"] == algorithm),
                                key=lambda r: r["size_bytes"])
                if not subset:
                    continue
                for axis, field in ((axes[0, col], "throughput_MB_s"), (axes[1, col], "median_us")):
                    axis.plot([r["size_bytes"] for r in subset], [r[field] for r in subset],
                              marker="o", color=color, linestyle="-" if mode == "auto" else "--",
                              label=f"{algorithm} / {mode}")
        for row in (0, 1):
            axes[row, col].set_xscale("log")
            axes[row, col].set_xlabel("Plaintext size (bytes, log scale)")
            axes[row, col].grid(True, which="both", alpha=0.25)
        axes[0, col].set_title("Encryption" if operation == "encrypt" else "Decryption + verification")
        axes[0, col].set_ylabel("Throughput (MB/s, decimal)")
        axes[0, col].legend(fontsize=7)
        axes[1, col].set_yscale("log")
        axes[1, col].set_ylabel("Median batch-average latency (microseconds, log)")
    figure.suptitle("AES-256-GCM vs ChaCha20-Poly1305 — local AEAD API benchmark")
    figure.savefig(output / "performance.png", dpi=170)
    plt.close(figure)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", default=DEFAULT_SIZES, help="Comma-separated sizes; KB/MB decimal, KiB/MiB binary")
    parser.add_argument("--modes", nargs="+", choices=MODES, default=list(MODES))
    parser.add_argument("--runs", type=int, default=3, help="Fresh worker processes per mode (default: 3)")
    parser.add_argument("--samples", type=int, default=7, help="Timed batches per case per run (default: 7)")
    parser.add_argument("--warmup", type=int, default=2)
    parser.add_argument("--target-ms", type=float, default=20, help="Target batch time; bounded to 4096 ops / 128 MB")
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "benchmark")
    parser.add_argument("--plot", action="store_true", help="Also create performance.png (requires matplotlib)")
    args = parser.parse_args(argv)
    if args.runs < 1 or args.samples < 1 or args.warmup < 0 or not math.isfinite(args.target_ms) or args.target_ms <= 0:
        parser.error("runs/samples/target-ms must be positive; warmup must be nonnegative")
    try:
        sizes = sorted({parse_size(value) for value in args.sizes.split(",")})
        modes = list(dict.fromkeys(args.modes))
        environments = {mode: worker_environment(mode) for mode in modes}
    except (argparse.ArgumentTypeError, ValueError) as exc:
        parser.error(str(exc))
    metadata = {
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "configuration": {"sizes_bytes": sizes, "modes": modes, "runs": args.runs,
                          "samples": args.samples, "warmup": args.warmup, "target_ms": args.target_ms,
                          "key_bits": 256, "nonce_bytes": 12, "tag_bytes": 16, "aad_bytes": len(AAD)},
        "inherited_openssl_ia32cap": os.environ.get("OPENSSL_ia32cap"),
        "invocation": [sys.executable, str(Path(__file__).resolve()), *(argv if argv is not None else sys.argv[1:])],
        "workers": [],
    }
    rows = []
    for run in range(1, args.runs + 1):
        # Alternate mode/algorithm order to reduce systematic ordering bias.
        for mode in (modes if run % 2 else modes[::-1]):
            config = {"run": run, "mode": mode, "sizes": sizes, "samples": args.samples,
                      "warmup": args.warmup, "target_ms": args.target_ms}
            completed = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--_worker"],
                                       input=json.dumps(config), text=True, encoding="utf-8",
                                       stdout=subprocess.PIPE, env=environments[mode], check=True)
            result = json.loads(completed.stdout)
            rows.extend(result.pop("rows"))
            metadata["workers"].append(result)
    metadata["finished_utc"] = datetime.now(timezone.utc).isoformat()
    summary = summarize(rows)
    output = args.output.resolve()
    write_results(output, metadata, rows, summary)
    if args.plot:
        plot_results(output, summary)
    print(f"Saved {len(rows)} batch samples / {len(summary)} cases to {output}")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--_worker"]:
        print(json.dumps(run_worker(json.load(sys.stdin))))
    else:
        raise SystemExit(main())
