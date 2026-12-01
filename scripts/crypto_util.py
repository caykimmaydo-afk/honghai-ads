"""Mã hoá cho web tĩnh nhiều người xem.

- Mỗi phần dữ liệu (danh mục, từng tài khoản QC, khách hàng) có KHOÁ RIÊNG, sinh từ DATA_KEY bằng HKDF.
- Mỗi người (chủ trang + người xem) có một "chùm khoá" trong keyring.json: chỉ chứa khoá của phần họ được xem,
  bọc bằng khoá sinh từ mật khẩu của họ (PBKDF2-SHA256 250k vòng). Web giải mã bằng WebCrypto.
"""
import base64, hashlib, json, os
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ITER = 250_000
b64 = lambda b: base64.b64encode(b).decode()
ub64 = base64.b64decode


def part_key(master: bytes, name: str) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=b"honghai-ads", info=name.encode()).derive(master)


def pw_key(pw: str, salt: bytes) -> bytes:
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER).derive(pw.encode())


def seal(key: bytes, data: bytes) -> dict:
    iv = os.urandom(12)
    return {"iv": b64(iv), "ct": b64(AESGCM(key).encrypt(iv, data, None))}


def unseal(key: bytes, box: dict) -> bytes:
    return AESGCM(key).decrypt(ub64(box["iv"]), ub64(box["ct"]), None)


def seal_json(key, obj):
    return seal(key, json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode())


def uid_of(username: str) -> str:
    """Giống web: 16 ký tự đầu SHA-256 của tên đăng nhập viết thường."""
    return hashlib.sha256(username.strip().lower().encode()).hexdigest()[:16]


def owner_entry(pw: str, payload: dict) -> dict:
    salt = os.urandom(16)
    return {"salt": b64(salt), **seal_json(pw_key(pw, salt), payload)}
