import os, struct
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305

ALGS = {1: AESGCM, 2: ChaCha20Poly1305}
HEADER = struct.Struct(">BBI")   

def encrypt(alg_id, key, plaintext, aad=b"", nonce=None):
    nonce = nonce or os.urandom(12)
    header = HEADER.pack(1, alg_id, len(aad))
    ct = ALGS[alg_id](key).encrypt(nonce, plaintext, header + aad)
    return header + nonce + aad + ct

def decrypt(key, packet):
    if len(packet) < HEADER.size + 12 + 16:
        raise ValueError("goi qua ngan")
    header = packet[:HEADER.size]
    version, alg_id, aad_len = HEADER.unpack(header)
    if version != 1 or alg_id not in ALGS:
        raise ValueError("phien ban hoac thuat toan khong ho tro")
    start = HEADER.size + 12
    nonce = packet[HEADER.size:start]
    aad = packet[start:start + aad_len]
    ct = packet[start + aad_len:]
    return ALGS[alg_id](key).decrypt(nonce, ct, header + aad), aad