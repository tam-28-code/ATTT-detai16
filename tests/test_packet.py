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

from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305

def test_vector_rfc8439():
    key = bytes(range(0x80, 0xa0))
    nonce = bytes.fromhex("070000004041424344454647")
    aad = bytes.fromhex("50515253c0c1c2c3c4c5c6c7")
    plaintext = bytes.fromhex(
        "4c616469657320616e642047656e746c"
        "656d656e206f662074686520636c6173"
        "73206f66202739393a20496620492063"
        "6f756c64206f6666657220796f75206f"
        "6e6c79206f6e652074697020666f7220"
        "746865206675747572652c2073756e73"
        "637265656e20776f756c642062652069"
        "742e"
    )
    ciphertext = bytes.fromhex(
        "d31a8d34648e60db7b86afbc53ef7ec2"
        "a4aded51296e08fea9e2b5a736ee62d6"
        "3dbea45e8ca9671282fafb69da92728b"
        "1a71de0a9e060b2905d6a5b67ecd3b36"
        "92ddbd7f2d778b8c9803aee328091b58"
        "fab324e4fad675945585808b4831d7bc"
        "3ff4def08e4b7a9de576d26586cec64b"
        "6116"
    )
    tag = bytes.fromhex("1ae10b594f09e26a7e902ecbd0600691")

    out = ChaCha20Poly1305(key).encrypt(nonce, plaintext, aad)
    assert out == ciphertext + tag