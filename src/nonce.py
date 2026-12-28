"""Quản lý nonce 96-bit (12 byte) và mô phỏng va chạm ngày sinh cho AEAD.

Hỗ trợ chuẩn nonce 12 byte của AES-GCM (NIST SP 800-38D) và
ChaCha20-Poly1305 (RFC 8439).
"""

from __future__ import annotations

import csv
import math
from pathlib import Path
import random
import secrets
import warnings

NONCE_SIZE = 12   # 96 bit — kích thước nonce chuẩn
PREFIX_SIZE = 4   # 32 bit định danh phiên/nút gửi
COUNTER_SIZE = 8  # 64 bit bộ đếm gói tin
MAX_COUNTER = (1 << (COUNTER_SIZE * 8)) - 1  # 2^64 - 1

# Theo NIST SP 800-38D mục 8.2.2: tối đa 2^32 lần mã hóa với nonce 96-bit ngẫu nhiên
# trên cùng một khóa để giữ xác suất va chạm <= 2^-32.
DEFAULT_RANDOM_REKEY_LIMIT = 1 << 32


class NonceExhaustedError(RuntimeError):
    """Ném ra khi không gian nonce của khóa hiện tại đã cạn (bắt buộc xoay vòng khóa)."""


class CounterNonceManager:
    """Quản lý nonce 96-bit dạng bộ đếm: 4 byte prefix + 8 byte counter tăng đơn điệu."""

    def __init__(
        self,
        prefix: bytes | None = None,
        start_counter: int = 0,
        max_counter: int = MAX_COUNTER,
    ) -> None:
        if prefix is None:
            prefix = secrets.token_bytes(PREFIX_SIZE)
        if not isinstance(prefix, (bytes, bytearray)) or len(prefix) != PREFIX_SIZE:
            raise ValueError(f"prefix phải dài đúng {PREFIX_SIZE} byte.")
        if not (0 <= max_counter <= MAX_COUNTER):
            raise ValueError(f"max_counter phải nằm trong [0, {MAX_COUNTER}].")
        if not (0 <= start_counter <= max_counter):
            raise ValueError(f"start_counter phải nằm trong [0, {max_counter}].")

        self._prefix: bytes = bytes(prefix)
        self._counter: int = start_counter
        self._max_counter: int = max_counter
        self._exhausted: bool = False

    @property
    def tien_to(self) -> bytes:
        return self._prefix

    @property
    def bo_dem(self) -> int:
        return self._counter

    @property
    def con_lai(self) -> int:
        if self._exhausted:
            return 0
        return self._max_counter - self._counter + 1

    def sinh_nonce(self) -> bytes:
        """Trả về nonce 12 byte tiếp theo và tăng bộ đếm; ném lỗi nếu đã cạn."""
        if self._exhausted or self._counter > self._max_counter:
            self._exhausted = True
            raise NonceExhaustedError(
                "Bộ đếm nonce đã đạt ngưỡng tối đa; cần xoay vòng khóa (rekey)."
            )

        current = self._counter
        self._counter += 1
        if current == self._max_counter:
            self._exhausted = True

        # Đóng gói 64-bit unsigned integer theo big-endian (khớp chuẩn network order của packet.py)
        return self._prefix + current.to_bytes(COUNTER_SIZE, byteorder="big", signed=False)


class RandomNonceManager:
    """Sinh nonce 96-bit ngẫu nhiên mật mã và cảnh báo/chặn khi chạm ngưỡng rekey."""

    def __init__(
        self,
        rekey_limit: int = DEFAULT_RANDOM_REKEY_LIMIT,
        warn_ratio: float = 0.8,
        enforce_limit: bool = True,
    ) -> None:
        if rekey_limit < 1:
            raise ValueError("rekey_limit phải >= 1.")
        if not (0.0 < warn_ratio <= 1.0):
            raise ValueError("warn_ratio phải nằm trong (0, 1].")

        self._rekey_limit: int = rekey_limit
        self._warn_threshold: int = max(1, int(rekey_limit * warn_ratio))
        self._enforce_limit: bool = enforce_limit
        self._count: int = 0
        self._warned: bool = False

    @property
    def da_sinh(self) -> int:
        return self._count

    @property
    def gioi_han_rekey(self) -> int:
        return self._rekey_limit

    @property
    def can_rekey(self) -> bool:
        return self._count >= self._rekey_limit

    def sinh_nonce(self) -> bytes:
        """Sinh nonce 12 byte bằng CSPRNG (secrets.token_bytes)."""
        if self._count >= self._rekey_limit:
            msg = (
                f"Đã chạm ngưỡng {self._rekey_limit} thông điệp cho nonce ngẫu nhiên; "
                "cần xoay vòng khóa!"
            )
            if self._enforce_limit:
                raise NonceExhaustedError(msg)
            warnings.warn(msg, UserWarning, stacklevel=2)

        nonce = secrets.token_bytes(NONCE_SIZE)
        self._count += 1

        if not self._warned and self._count >= self._warn_threshold:
            self._warned = True
            warnings.warn(
                f"Đã sinh {self._count}/{self._rekey_limit} nonce ngẫu nhiên; "
                "hãy chuẩn bị xoay vòng khóa.",
                UserWarning,
                stacklevel=2,
            )

        return nonce

def tinh_xac_suat_va_cham(num_messages: int, bit_length: int = 96) -> float:
    """Tính xác suất va chạm lý thuyết (bài toán ngày sinh) trên không gian bit_length bit."""
    if num_messages < 0:
        raise ValueError("num_messages phải >= 0.")
    if bit_length < 1:
        raise ValueError("bit_length phải >= 1.")
    if num_messages <= 1:
        return 0.0

    space = 1 << bit_length
    if num_messages > space:
        return 1.0  # Nguyên lý Dirichlet (Pigeonhole): chắc chắn có trùng lặp

    exponent = (num_messages * (num_messages - 1)) / (2.0 * space)
    return -math.expm1(-exponent)


def mo_phong_va_cham_nonce(
    bit_length: int,
    num_messages: int,
    trials: int = 200,
    seed: int = 42,
) -> dict[str, int | float]:
    """Mô phỏng Monte Carlo số lần xảy ra va chạm trên không gian nonce thu nhỏ.

    Lưu ý: Chỉ dùng random.Random(seed) cho MÔ PHỎNG để tái tạo kết quả trên máy khác.
    """
    if bit_length < 1 or num_messages < 1 or trials < 1:
        raise ValueError("bit_length, num_messages và trials phải >= 1.")

    rng = random.Random(seed)
    collisions = 0

    for _ in range(trials):
        seen: set[int] = set()
        for _ in range(num_messages):
            value = rng.getrandbits(bit_length)
            if value in seen:
                collisions += 1
                break  # Đã xảy ra ít nhất 1 va chạm trong lượt thử này -> dừng sớm
            seen.add(value)

    empirical_prob = collisions / trials
    theoretical_prob = tinh_xac_suat_va_cham(num_messages, bit_length)
    return {
        "bit_length": bit_length,
        "num_messages": num_messages,
        "trials": trials,
        "seed": seed,
        "collisions": collisions,
        "empirical_prob": empirical_prob,
        "theoretical_prob": theoretical_prob,
        "abs_error": abs(empirical_prob - theoretical_prob),
    }


def xuat_csv_va_cham_nonce(
    output_path: Path,
    seed: int = 42,
) -> list[dict[str, int | float]]:
    """Chạy bộ mô phỏng chuẩn (16-bit, 20-bit, 24-bit) với seed cố định và xuất ra CSV."""
    scenarios = [
        # (bit_length, danh sách số thông điệp q quanh ngưỡng ngày sinh 2^(bit/2), số lượt thử)
        (16, [64, 128, 256, 384, 512, 768], 300),
        (20, [256, 512, 1024, 1536, 2048, 3072], 150),
        (24, [1024, 2048, 4096, 6144, 8192], 60),
    ]

    rows: list[dict[str, int | float]] = []
    for idx, (bits, counts, trials) in enumerate(scenarios):
        for step, q in enumerate(counts):
            # Tạo seed con xác định cho từng mốc để các thí nghiệm độc lập nhưng vẫn tái tạo 100%
            case_seed = seed + idx * 1000 + step
            rows.append(mo_phong_va_cham_nonce(bits, q, trials=trials, seed=case_seed))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    return rows


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    csv_path = root / "results" / "nonce_collision.csv"
    data = xuat_csv_va_cham_nonce(csv_path, seed=42)
    print(f"Đã xuất {len(data)} dòng kết quả mô phỏng va chạm ra {csv_path}")