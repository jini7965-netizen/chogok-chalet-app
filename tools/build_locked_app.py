#!/usr/bin/env python3
"""초곡샬레 자체 플랫폼 → 잠금(암호화) PWA index.html 빌드.

원본 HTML 전체를 PBKDF2-SHA256(200,000회) 로 키를 만들고 AES-256-GCM 으로 암호화한 뒤,
Base64 암호문만 담은 잠금 화면(index.html)을 만든다. 평문은 결과물에 남지 않는다.

사용 예:
    python3 tools/build_locked_app.py --password '****' \
        --src ../downloads/초곡샬레_자체플랫폼_시안.html --out ./index.html
    python3 tools/build_locked_app.py --verify-only --password '****' --out ./index.html
"""
import argparse
import base64
import datetime
import json
import os
import re
import sys

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ITERATIONS = 200_000
AAD = b"chogok-chalet/v1"
WRAP = 4000  # Base64 줄바꿈 폭

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "lock_template.html")

# 평문이 새어 나왔는지 확인할 대표 문자열 (개인정보·앱 내부 마커)
PROBES = [
    "OPS_DATA", "ARCHIVE_DATA", "KIDS26_DATA", "ops-app", "ledgerPhotos",
    "꽃잎반", "새싹반", "잎새반", "풀잎반", "관찰일지", "알림장",
    "2차 시안",
]


def b64e(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def b64d(s: str) -> bytes:
    return base64.b64decode(re.sub(r"\s+", "", s))


def wrap(s: str, width: int = WRAP) -> str:
    return "\n".join(s[i:i + width] for i in range(0, len(s), width))


def derive(password: str, salt: bytes, iterations: int = ITERATIONS) -> bytes:
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt,
                      iterations=iterations).derive(password.encode("utf-8"))


def decrypt_payload(out_html: str, password: str):
    m = re.search(r'<script id="cgp" type="text/plain">(.*?)</script>', out_html, re.S)
    if not m:
        raise SystemExit("빌드 결과에서 암호문(cgp)을 찾지 못했습니다.")
    blob = b64d(m.group(1))
    salt_m = re.search(r"var SALT_B64 = '([A-Za-z0-9+/=]+)'", out_html)
    iv_m = re.search(r"var IV_B64   = '([A-Za-z0-9+/=]+)'", out_html)
    it_m = re.search(r"var KDF_ITER = (\d+);", out_html)
    if not (salt_m and iv_m and it_m):
        raise SystemExit("빌드 파라미터(salt/iv/iter)를 읽지 못했습니다.")
    key = derive(password, b64d(salt_m.group(1)), int(it_m.group(1)))
    return AESGCM(key).decrypt(b64d(iv_m.group(1)), blob, AAD)


def build(src: str, out: str, password: str, iterations: int = ITERATIONS) -> dict:
    raw = open(src, "rb").read()
    text = raw.decode("utf-8")

    salt = os.urandom(16)
    iv = os.urandom(12)
    key = derive(password, salt, iterations)
    ct = AESGCM(key).encrypt(iv, raw, AAD)
    payload = b64e(ct)

    tpl = open(TEMPLATE, encoding="utf-8").read()
    html = (tpl
            .replace("__PAYLOAD__", wrap(payload))
            .replace("__KDF_ITER__", str(iterations))
            .replace("__ITER__", str(iterations))
            .replace("__ITER_LABEL__", f"{iterations:,}")
            .replace("__SALT_B64__", b64e(salt))
            .replace("__IV_B64__", b64e(iv))
            .replace("__CIPHER_BYTES__", str(len(ct)))
            .replace("__INPUTMODE__", "numeric" if password.isdigit() else "text"))

    for ph in ("__PAYLOAD__", "__ITER__", "__SALT_B64__", "__IV_B64__",
               "__CIPHER_BYTES__", "__INPUTMODE__", "__ITER_LABEL__", "__KDF_ITER__"):
        if ph in html:
            raise SystemExit(f"치환되지 않은 자리표시자: {ph}")

    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)

    return {
        "src_bytes": len(raw),
        "cipher_bytes": len(ct),
        "payload_b64_chars": len(payload),
        "out_bytes": os.path.getsize(out),
        "salt": b64e(salt),
        "iv": b64e(iv),
        "iterations": iterations,
        "built_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    }


def verify(out: str, password: str, src: str = None) -> dict:
    html = open(out, encoding="utf-8").read()
    pb = decrypt_payload(html, password)
    ok_src = None
    if src:
        ok_src = pb == open(src, "rb").read()

    # 암호문(Base64) 부분을 제외한 '잠금 화면' 텍스트만 검사한다.
    m = re.search(r'(<script id="cgp" type="text/plain">)(.*?)(</script>)', html, re.S)
    shell_text = html[:m.start(2)] + html[m.end(2):]
    tpl = open(TEMPLATE, encoding="utf-8").read()

    leaks = []
    if password and password in shell_text:
        leaks.append(f"비밀번호({password})가 잠금 화면에 남아 있음")
    for probe in PROBES:
        if probe in shell_text and probe not in tpl:
            leaks.append(probe)

    # 원본에서 고르게 뽑은 80자 조각이 잠금 화면 틀에 그대로 남아 있지 않은지
    # (템플릿 자체에 있는 공통 스캐폴딩은 제외)
    if src:
        text = open(src, encoding="utf-8").read()
        step = max(1, len(text) // 60)
        for i in range(0, max(1, len(text) - 80), step):
            chunk = text[i:i + 80]
            if not chunk.strip():
                continue
            if chunk in shell_text and chunk not in tpl:
                leaks.append(f"원본 조각 @{i}")
                break

    return {
        "payload_decrypts": True,
        "plaintext_bytes": len(pb),
        "matches_source": ok_src,
        "leaks": leaks,
        "password_in_ciphertext_by_chance": bool(password and password in html),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src")
    ap.add_argument("--out", required=True)
    ap.add_argument("--password", required=True)
    ap.add_argument("--iterations", type=int, default=ITERATIONS)
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()

    if args.verify_only:
        print(json.dumps(verify(args.out, args.password, args.src), ensure_ascii=False, indent=2))
        return

    info = build(args.src, args.out, args.password, args.iterations)
    print(json.dumps(info, ensure_ascii=False, indent=2))
    print(json.dumps(verify(args.out, args.password, args.src), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
