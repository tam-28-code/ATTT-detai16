import os
import pytest
from cryptography.exceptions import InvalidTag
from packet import encrypt, decrypt

DATA = b"du lieu bi mat"
AAD = b"header-demo"

@pytest.mark.parametrize("alg", [1, 2])
def test_giai_ma_dung(alg):
    key = os.urandom(32)
    assert decrypt(key, encrypt(alg, key, DATA, AAD)) == (DATA, AAD)

@pytest.mark.parametrize("alg", [1, 2])
def test_sua_mot_bit_bi_tu_choi(alg):
    key = os.urandom(32)
    packet = encrypt(alg, key, DATA, AAD)
    for i in range(len(packet) * 8):
        bad = bytearray(packet)
        bad[i // 8] ^= 1 << (i % 8)
        with pytest.raises((InvalidTag, ValueError)):
            decrypt(key, bytes(bad))

@pytest.mark.parametrize("alg", [1, 2])
def test_sai_khoa(alg):
    packet = encrypt(alg, os.urandom(32), DATA, AAD)
    with pytest.raises(InvalidTag):
        decrypt(os.urandom(32), packet)

@pytest.mark.parametrize("alg", [1, 2])
def test_goi_bi_cat(alg):
    key = os.urandom(32)
    packet = encrypt(alg, key, DATA, AAD)
    for n in range(len(packet)):
        with pytest.raises((InvalidTag, ValueError)):
            decrypt(key, packet[:n])