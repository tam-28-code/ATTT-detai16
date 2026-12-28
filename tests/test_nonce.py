"""Bộ kiểm thử cho module quản lý nonce, mô phỏng va chạm và hậu quả tái sử dụng nonce."""

from __future__ import annotations

import csv
import secrets
import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305

from nonce import (
    MAX_COUNTER,
    NONCE_SIZE,
    CounterNonceManager,
    NonceExhaustedError,
    RandomNonceManager,
    mo_phong_va_cham_nonce,
    tinh_xac_suat_va_cham,
    xuat_csv_va_cham_nonce,
)
from packet import decrypt, encrypt


def xor_chuoi_byte(a: bytes, b: bytes) -> bytes:
    """Thực hiện phép XOR từng byte giữa hai chuỗi byte cùng độ dài."""
    assert len(a) == len(b)
    return bytes(x ^ y for x, y in zip(a, b))


# =============================================================================
# NHÓM 1: UNIT TEST CHO CounterNonceManager, RandomNonceManager VÀ TÍCH HỢP
# =============================================================================

def test_counter_tang_dan():
    prefix = b"\xaa\xbb\xcc\xdd"
    mgr = CounterNonceManager(prefix=prefix, start_counter=0)

    nonces = [mgr.sinh_nonce() for _ in range(100)]
    assert all(len(n) == NONCE_SIZE for n in nonces)
    assert len(set(nonces)) == 100  # Không có nonce nào trùng nhau
    assert mgr.tien_to == prefix

    # Kiểm tra prefix giữ nguyên và counter tăng đúng 0, 1, 2, ... theo big-endian
    for expected_idx, n in enumerate(nonces):
        assert n[:4] == prefix
        assert int.from_bytes(n[4:], "big") == expected_idx
    assert mgr.bo_dem == 100


def test_counter_chan_tran():
    mgr = CounterNonceManager(prefix=b"\x01\x02\x03\x04", start_counter=0, max_counter=2)
    assert mgr.con_lai == 3

    assert int.from_bytes(mgr.sinh_nonce()[4:], "big") == 0
    assert int.from_bytes(mgr.sinh_nonce()[4:], "big") == 1
    assert int.from_bytes(mgr.sinh_nonce()[4:], "big") == 2
    assert mgr.con_lai == 0

    # Gọi thêm lần nữa phải bị chặn tuyệt đối (fail-closed)
    with pytest.raises(NonceExhaustedError):
        mgr.sinh_nonce()
    # Gọi tiếp lần nữa vẫn bị chặn, không quay vòng về 0
    with pytest.raises(NonceExhaustedError):
        mgr.sinh_nonce()


def test_counter_bien_64bit():
    """Kiểm tra hoạt động chính xác ngay biên trên 2^64 - 1."""
    mgr = CounterNonceManager(prefix=b"\x10\x20\x30\x40", start_counter=MAX_COUNTER)
    last_nonce = mgr.sinh_nonce()
    assert len(last_nonce) == NONCE_SIZE
    assert last_nonce[4:] == b"\xff" * 8
    assert mgr.con_lai == 0

    with pytest.raises(NonceExhaustedError):
        mgr.sinh_nonce()


def test_counter_loi_tham_so():
    with pytest.raises(ValueError):
        CounterNonceManager(prefix=b"\x01\x02")  # Sai độ dài prefix (!= 4 byte)
    with pytest.raises(ValueError):
        CounterNonceManager(start_counter=-1)
    with pytest.raises(ValueError):
        CounterNonceManager(start_counter=5, max_counter=4)
    with pytest.raises(ValueError):
        CounterNonceManager(max_counter=MAX_COUNTER + 1)


def test_random_canh_bao_va_chan():
    # Đặt ngưỡng nhỏ (10 gói, cảnh báo ở 80% = 8 gói) để kiểm thử nhanh
    mgr = RandomNonceManager(rekey_limit=10, warn_ratio=0.8, enforce_limit=True)
    assert mgr.gioi_han_rekey == 10
    assert mgr.can_rekey is False

    nonces = [mgr.sinh_nonce() for _ in range(7)]

    # Gói thứ 8 chạm ngưỡng 80% -> phải phát cảnh báo UserWarning
    with pytest.warns(UserWarning, match="xoay vòng khóa"):
        nonces.append(mgr.sinh_nonce())

    nonces.append(mgr.sinh_nonce())  # gói 9
    nonces.append(mgr.sinh_nonce())  # gói 10 (đạt giới hạn)
    assert mgr.da_sinh == 10
    assert mgr.can_rekey is True
    assert all(len(n) == NONCE_SIZE for n in nonces)

    # Gói thứ 11 vượt giới hạn -> phải ném NonceExhaustedError
    with pytest.raises(NonceExhaustedError):
        mgr.sinh_nonce()


def test_random_chi_canh_bao():
    mgr = RandomNonceManager(rekey_limit=2, warn_ratio=0.5, enforce_limit=False)
    with pytest.warns(UserWarning):
        mgr.sinh_nonce()  # 1/2 -> chạm warn_ratio
    mgr.sinh_nonce()      # 2/2 -> đạt ngưỡng
    with pytest.warns(UserWarning):
        extra = mgr.sinh_nonce()  # 3/2 -> cảnh báo vì enforce_limit=False
    assert len(extra) == NONCE_SIZE


def test_random_loi_tham_so():
    with pytest.raises(ValueError):
        RandomNonceManager(rekey_limit=0)
    with pytest.raises(ValueError):
        RandomNonceManager(warn_ratio=0.0)
    with pytest.raises(ValueError):
        RandomNonceManager(warn_ratio=1.5)


@pytest.mark.parametrize("alg_id", [1, 2])
def test_ghep_packet(alg_id):
    """Kiểm tra truyền nonce từ nonce.py sang packet.py hoạt động trơn tru."""
    key = secrets.token_bytes(32)
    counter_mgr = CounterNonceManager()
    random_mgr = RandomNonceManager(rekey_limit=100)

    for mgr in (counter_mgr, random_mgr):
        nonce = mgr.sinh_nonce()
        pkt = encrypt(alg_id, key, b"xin chao AEAD", aad=b"meta=1", nonce=nonce)
        # Nonce nằm ở byte 6..18 ngay sau header 6 byte của packet.py
        assert pkt[6:18] == nonce
        pt, aad = decrypt(key, pkt)
        assert (pt, aad) == (b"xin chao AEAD", b"meta=1")


# =============================================================================
# NHÓM 2: XÁC SUẤT VA CHẠM 96-BIT & MÔ PHỎNG NGÀY SINH CÓ SEED
# =============================================================================

def test_va_cham_96bit_nist():
    assert tinh_xac_suat_va_cham(0, bit_length=96) == 0.0
    assert tinh_xac_suat_va_cham(1, bit_length=96) == 0.0

    # Ở 2^32 thông điệp (giới hạn NIST SP 800-38D): xác suất ~ 2^-33 (< 2^-32)
    p_2_32 = tinh_xac_suat_va_cham(1 << 32, bit_length=96)
    assert 0.0 < p_2_32 < 2**-32
    assert p_2_32 == pytest.approx(2**-33, rel=1e-6)

    # Ở 2^48 thông điệp (ngưỡng ngày sinh căn bậc hai của 2^96): xác suất ~ 1 - e^(-0.5) ~ 0.3935
    p_2_48 = tinh_xac_suat_va_cham(1 << 48, bit_length=96)
    assert p_2_48 == pytest.approx(0.393469, rel=1e-4)

    # Quá không gian bit -> chắc chắn 100% có va chạm (nguyên lý Dirichlet)
    assert tinh_xac_suat_va_cham(17, bit_length=4) == 1.0


def test_mo_phong_va_cham_seed():
    run1 = mo_phong_va_cham_nonce(bit_length=16, num_messages=256, trials=400, seed=42)
    run2 = mo_phong_va_cham_nonce(bit_length=16, num_messages=256, trials=400, seed=42)

    # Cùng seed phải cho kết quả trùng khớp tuyệt đối
    assert run1 == run2
    # Tỷ lệ va chạm thực nghiệm phải bám sát lý thuyết (~0.392)
    assert run1["abs_error"] < 0.08


def test_xuat_csv_va_cham(tmp_path):
    csv_file = tmp_path / "nonce_collision.csv"
    rows = xuat_csv_va_cham_nonce(csv_file, seed=42)

    assert csv_file.exists()
    with csv_file.open("r", encoding="utf-8", newline="") as f:
        loaded = list(csv.DictReader(f))

    assert len(loaded) == len(rows)
    assert {"16", "20", "24"} == {r["bit_length"] for r in loaded}
    assert all(float(r["abs_error"]) < 0.15 for r in loaded)


# =============================================================================
# NHÓM 3: CHỨNG MINH HẬU QUẢ TÁI SỬ DỤNG NONCE (C1 XOR C2 == P1 XOR P2)
# =============================================================================

@pytest.mark.parametrize("cipher_cls", [AESGCM, ChaCha20Poly1305])
def test_lap_nonce_lo_xor(cipher_cls):
    """Chứng minh dùng lại (key, nonce) triệt tiêu keystream và làm lộ P1 XOR P2."""
    key = secrets.token_bytes(32)
    reused_nonce = secrets.token_bytes(NONCE_SIZE)
    cipher = cipher_cls(key)

    p1 = b"Chuyen khoan 100.000 VND den TK A"
    p2 = b"Chuyen khoan 999.000 VND den TK B"
    assert len(p1) == len(p2)

    # Cố tình mã hóa 2 bản rõ khác nhau bằng CÙNG (key, nonce)
    out1 = cipher.encrypt(reused_nonce, p1, b"aad-1")
    out2 = cipher.encrypt(reused_nonce, p2, b"aad-2")

    # Cắt bỏ 16 byte tag ở cuối để lấy đúng phần bản mã C1, C2
    c1, c2 = out1[:-16], out2[:-16]

    # 1. Kiểm chứng đẳng thức mật mã: C1 XOR C2 == P1 XOR P2
    assert xor_chuoi_byte(c1, c2) == xor_chuoi_byte(p1, p2)

    # 2. Kẻ tấn công biết P1 (không cần key) khôi phục nguyên vẹn P2:
    recovered_p2 = xor_chuoi_byte(xor_chuoi_byte(c1, c2), p1)
    assert recovered_p2 == p2
