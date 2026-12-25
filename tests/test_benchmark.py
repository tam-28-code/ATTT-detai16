"""Functional tests for measurement correctness, never assert machine speeds."""

import argparse
import csv
import gc
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305
from cryptography.exceptions import InvalidTag

from benchmark import AES_CAP_MASK, benchmark_case, parse_size, summarize, worker_environment


@pytest.mark.parametrize("text,expected", [("1KB", 1000), ("100MB", 100_000_000),
                                          ("1KiB", 1024), (" 2 mib ", 2 * 1048576)])
def test_explicit_size_units(text, expected):
    assert parse_size(text) == expected


@pytest.mark.parametrize("text", ["0", "-1KB", "NaN", "101MiB", "1GB", ""])
def test_reject_invalid_sizes(text):
    with pytest.raises(argparse.ArgumentTypeError):
        parse_size(text)


def test_mode_overrides_are_isolated(monkeypatch):
    monkeypatch.setenv("OPENSSL_ia32cap", "0")
    assert "OPENSSL_ia32cap" not in worker_environment("auto", "AMD64")
    assert worker_environment("aes_hw_disabled", "AMD64")["OPENSSL_ia32cap"] == AES_CAP_MASK
    assert os.environ["OPENSSL_ia32cap"] == "0"
    with pytest.raises(ValueError, match="requires x86/x64"):
        worker_environment("aes_hw_disabled", "arm64")


@pytest.mark.parametrize("factory", [AESGCM, ChaCha20Poly1305])
@pytest.mark.parametrize("operation", ["encrypt", "decrypt"])
def test_roundtrip_and_unique_encryption_nonces(factory, operation):
    encryption_nonces = []

    class RecordingCipher:
        def __init__(self, key):
            self.cipher = factory(key)

        def encrypt(self, nonce, plaintext, aad):
            encryption_nonces.append(nonce)
            return self.cipher.encrypt(nonce, plaintext, aad)

        def decrypt(self, nonce, ciphertext, aad):
            return self.cipher.decrypt(nonce, ciphertext, aad)

    samples = benchmark_case(RecordingCipher, 1000, operation, samples=3, warmup=2, target_ms=0.01)
    assert len(samples) == 3
    assert all(row["iterations"] > 0 and row["elapsed_ns"] > 0 for row in samples)
    assert len(encryption_nonces) == len(set(encryption_nonces))
    assert all(len(nonce) == 12 for nonce in encryption_nonces)


def test_summary_uses_per_operation_time_and_decimal_throughput():
    rows = [{"mode": "auto", "algorithm": "AES-256-GCM", "operation": "encrypt",
             "size_bytes": 1000, "iterations": count, "elapsed_ns": elapsed}
            for count, elapsed in [(2, 4000), (5, 20000), (1, 3000)]]
    result, = summarize(rows)
    assert result["median_us"] == 3
    assert result["throughput_MB_s"] == pytest.approx(1000 / 3)
    assert result["p95_batch_us"] == pytest.approx(3.9)
    assert result["batch_samples"] == 3


def test_bad_output_aborts_measurement_and_restores_gc():
    class CorruptAfterSetup:
        def __init__(self, key):
            self.cipher = AESGCM(key)
            self.calls = 0

        def encrypt(self, nonce, plaintext, aad):
            self.calls += 1
            result = self.cipher.encrypt(nonce, plaintext, aad)
            return result if self.calls == 1 else result[:-1] + bytes([result[-1] ^ 1])

        def decrypt(self, nonce, ciphertext, aad):
            return self.cipher.decrypt(nonce, ciphertext, aad)

    previous = gc.isenabled()
    with pytest.raises(InvalidTag):
        benchmark_case(CorruptAfterSetup, 1000, "encrypt", samples=1, warmup=1, target_ms=1)
    assert gc.isenabled() == previous


def test_cli_workers_and_exported_results(tmp_path):
    script = Path(__file__).resolve().parents[1] / "src" / "benchmark.py"
    modes = (["auto", "aes_hw_disabled"]
             if platform.machine().lower() in {"amd64", "x86_64", "x86", "i386", "i686"} else ["auto"])
    subprocess.run([sys.executable, str(script), "--sizes", "1KB,4KB", "--runs", "1",
                    "--samples", "2", "--warmup", "1", "--target-ms", "0.01",
                    "--output", str(tmp_path), "--modes", *modes], check=True, capture_output=True, text=True)
    metadata = json.loads((tmp_path / "metadata.json").read_text(encoding="utf-8"))
    with (tmp_path / "raw.csv").open(encoding="utf-8", newline="") as handle:
        raw = list(csv.DictReader(handle))
    with (tmp_path / "summary.csv").open(encoding="utf-8", newline="") as handle:
        summary = list(csv.DictReader(handle))
    assert len(raw) == len(modes) * 2 * 2 * 2 * 2
    assert len(summary) == len(modes) * 2 * 2 * 2
    assert metadata["configuration"]["sizes_bytes"] == [1000, 4000]
    for worker in metadata["workers"]:
        expected = None if worker["mode"] == "auto" else AES_CAP_MASK
        assert worker["environment"]["openssl_ia32cap"] == expected
        assert worker["environment"]["openssl"].startswith("OpenSSL")
    assert (tmp_path / "summary.md").is_file()
