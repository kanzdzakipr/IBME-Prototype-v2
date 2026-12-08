"""
BrIMMS AI - APS Model Uploader & Translator
============================================
Langkah pakai:
  1. Daftar app di https://aps.autodesk.com  →  My Apps → Create App
     Pilih API: Model Derivative API
     Callback URL: http://localhost (boleh dummy)
     Catat CLIENT_ID dan CLIENT_SECRET

  2. Jalankan:
       python aps_upload.py --id CLIENT_ID --secret CLIENT_SECRET --file path/ke/model.rvt

  3. Script akan print URN baru + update .env otomatis.
     Setelah itu restart server → BIM viewer langsung pakai model baru.

Dependency: pip install requests
"""

import argparse
import base64
import os
import sys
import time

try:
    import requests
except ImportError:
    print("[ERROR] Perlu: pip install requests")
    sys.exit(1)

APS_BASE      = "https://developer.api.autodesk.com"
BUCKET_KEY    = "brimms-bridge-models"   # nama bucket OSS (huruf kecil, unik per region)
BUCKET_POLICY = "transient"             # transient=24h | temporary=30hari | persistent


# ─── helpers ─────────────────────────────────────────────────────────────────

def get_token(client_id: str, client_secret: str) -> str:
    print("[1/5] Mendapatkan access token APS...")
    r = requests.post(
        f"{APS_BASE}/authentication/v2/token",
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "grant_type": "client_credentials",
            "scope": "bucket:create bucket:read data:write data:read viewables:read",
        },
        timeout=15,
    )
    if not r.ok:
        print(f"[ERROR] Auth gagal ({r.status_code}): {r.text[:300]}")
        sys.exit(1)
    token = r.json()["access_token"]
    print("       Token OK.")
    return token


def ensure_bucket(token: str) -> None:
    print(f"[2/5] Memeriksa bucket '{BUCKET_KEY}'...")
    headers = {"Authorization": f"Bearer {token}"}

    # Cek apakah bucket sudah ada
    r = requests.get(
        f"{APS_BASE}/oss/v2/buckets/{BUCKET_KEY}/details",
        headers=headers, timeout=10,
    )
    if r.status_code == 200:
        print("       Bucket sudah ada.")
        return
    if r.status_code == 404:
        print("       Membuat bucket baru...")
        r2 = requests.post(
            f"{APS_BASE}/oss/v2/buckets",
            headers={**headers, "Content-Type": "application/json"},
            json={"bucketKey": BUCKET_KEY, "policyKey": BUCKET_POLICY},
            timeout=10,
        )
        if not r2.ok:
            print(f"[ERROR] Buat bucket gagal ({r2.status_code}): {r2.text[:300]}")
            sys.exit(1)
        print("       Bucket dibuat.")
    else:
        print(f"[ERROR] Cek bucket gagal ({r.status_code}): {r.text[:200]}")
        sys.exit(1)


def upload_file(token: str, file_path: str) -> str:
    """Upload via signed S3 flow (OSS v2 direct-PUT/resumable endpoints are deprecated)."""
    file_name = os.path.basename(file_path)
    file_size = os.path.getsize(file_path)
    print(f"[3/5] Upload '{file_name}' ({file_size/1024/1024:.1f} MB)...")

    headers = {"Authorization": f"Bearer {token}"}
    part_size = 5 * 1024 * 1024  # small parts - flaky/slow connections drop long-running PUTs
    num_parts = max(1, (file_size + part_size - 1) // part_size)

    params = {"minutesExpiration": 60}
    if num_parts > 1:
        params["parts"] = num_parts
    r = requests.get(
        f"{APS_BASE}/oss/v2/buckets/{BUCKET_KEY}/objects/{file_name}/signeds3upload",
        headers=headers,
        params=params,
        timeout=30,
    )
    if not r.ok:
        print(f"[ERROR] Minta signed URL gagal ({r.status_code}): {r.text[:300]}")
        sys.exit(1)
    signed = r.json()
    upload_key = signed["uploadKey"]
    urls = signed["urls"]

    with open(file_path, "rb") as f:
        for i, url in enumerate(urls):
            chunk = f.read(part_size)
            for attempt in range(1, 4):
                try:
                    put_r = requests.put(url, data=chunk, timeout=600)
                    if put_r.ok:
                        break
                    print(f"[WARN] Part {i+1}/{len(urls)} gagal ({put_r.status_code}), percobaan {attempt}/3...")
                except requests.exceptions.RequestException as e:
                    print(f"[WARN] Part {i+1}/{len(urls)} error ({e.__class__.__name__}), percobaan {attempt}/3...")
                    put_r = None
                time.sleep(2)
            else:
                print(f"[ERROR] Part {i+1}/{len(urls)} gagal setelah 3 percobaan.")
                sys.exit(1)
            print(f"       Part {i+1}/{len(urls)} OK ({(i+1)*part_size/1024/1024:.1f}/{file_size/1024/1024:.1f} MB)")
    print()

    comp_r = requests.post(
        f"{APS_BASE}/oss/v2/buckets/{BUCKET_KEY}/objects/{file_name}/signeds3upload",
        headers={**headers, "Content-Type": "application/json"},
        json={"uploadKey": upload_key},
        timeout=60,
    )
    if not comp_r.ok:
        print(f"[ERROR] Finalize upload gagal ({comp_r.status_code}): {comp_r.text[:300]}")
        sys.exit(1)
    obj = comp_r.json()

    oss_urn = obj.get("objectId") or \
              f"urn:adsk.objects:os.object:{BUCKET_KEY}/{file_name}"
    print(f"       Upload selesai. Object ID: {oss_urn[:80]}...")
    return oss_urn


def start_translation(token: str, oss_urn: str) -> str:
    print("[4/5] Memulai translasi ke SVF2...")
    b64_urn = base64.urlsafe_b64encode(oss_urn.encode()).rstrip(b"=").decode()

    r = requests.post(
        f"{APS_BASE}/modelderivative/v2/designdata/job",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "x-ads-force": "true",
        },
        json={
            "input": {"urn": b64_urn},
            "output": {
                "formats": [{"type": "svf2", "views": ["2d", "3d"]}]
            },
        },
        timeout=30,
    )
    if not r.ok:
        print(f"[ERROR] Translasi gagal ({r.status_code}): {r.text[:300]}")
        sys.exit(1)
    print(f"       Job dimulai. Status: {r.json().get('result', 'created')}")
    return b64_urn


def poll_translation(token: str, b64_urn: str) -> None:
    print("[5/5] Menunggu translasi selesai (bisa 1-5 menit)...")
    headers = {"Authorization": f"Bearer {token}"}
    dots = 0
    while True:
        r = requests.get(
            f"{APS_BASE}/modelderivative/v2/designdata/{b64_urn}/manifest",
            headers=headers, timeout=15,
        )
        if r.ok:
            data = r.json()
            status   = data.get("status", "")
            progress = data.get("progress", "")
            print(f"       Status: {status} {progress}" + " " * 20, end="\r")
            if status == "success":
                print("\n       Translasi SELESAI!")
                return
            if status == "failed":
                print(f"\n[ERROR] Translasi gagal: {data}")
                sys.exit(1)
        time.sleep(5)
        dots += 1


def update_env(client_id: str, client_secret: str, b64_urn: str) -> None:
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    lines = []
    if os.path.exists(env_path):
        with open(env_path, encoding="utf-8") as f:
            lines = f.readlines()

    def set_var(key, value):
        for i, line in enumerate(lines):
            if line.startswith(f"{key}="):
                lines[i] = f"{key}={value}\n"
                return
        lines.append(f"{key}={value}\n")

    set_var("FORGE_CLIENT_ID", client_id)
    set_var("FORGE_CLIENT_SECRET", client_secret)

    with open(env_path, "w", encoding="utf-8") as f:
        f.writelines(lines)
    print(f"\n.env diupdate: FORGE_CLIENT_ID, FORGE_CLIENT_SECRET")


def update_bim_html(b64_urn: str) -> None:
    html_path = os.path.join(os.path.dirname(__file__), "templates", "bim.html")
    with open(html_path, encoding="utf-8") as f:
        content = f.read()

    import re
    new_content = re.sub(
        r"(const FORGE_URN\s*=\s*')[^']*(')",
        rf"\g<1>{b64_urn}\g<2>",
        content,
    )
    if new_content == content:
        print("[WARN] Tidak bisa update FORGE_URN di bim.html - cari baris 'const FORGE_URN' dan update manual.")
        return

    with open(html_path, "w", encoding="utf-8") as f:
        f.write(new_content)
    print(f"bim.html diupdate: FORGE_URN baru = {b64_urn[:60]}...")


# ─── main ────────────────────────────────────────────────────────────────────

def main():
    global BUCKET_KEY

    parser = argparse.ArgumentParser(description="Upload RVT ke APS dan dapatkan URN")
    parser.add_argument("--id",     required=True,  help="APS Client ID")
    parser.add_argument("--secret", required=True,  help="APS Client Secret")
    parser.add_argument("--file",   required=True,  help="Path ke file .rvt / .ifc / .nwd")
    parser.add_argument("--bucket", default=BUCKET_KEY, help=f"Nama bucket OSS (default: {BUCKET_KEY})")
    parser.add_argument("--no-update", action="store_true", help="Jangan update .env dan bim.html otomatis")
    args = parser.parse_args()

    BUCKET_KEY = args.bucket.lower().replace(" ", "-")

    if not os.path.isfile(args.file):
        print(f"[ERROR] File tidak ditemukan: {args.file}")
        sys.exit(1)

    print("=" * 56)
    print(" BrIMMS AI - APS Uploader")
    print("=" * 56)

    token   = get_token(args.id, args.secret)
    ensure_bucket(token)
    oss_urn = upload_file(token, args.file)
    b64_urn = start_translation(token, oss_urn)
    poll_translation(token, b64_urn)

    print("\n" + "=" * 56)
    print(" SELESAI")
    print("=" * 56)
    print(f"\nURN (base64):\n  {b64_urn}\n")

    if not args.no_update:
        update_env(args.id, args.secret, b64_urn)
        update_bim_html(b64_urn)
        print("\nRestart server untuk apply perubahan:")
        print("  python app.py   atau   gunicorn -w 4 app:app")
    else:
        print("Tambahkan ke .env:")
        print(f"  FORGE_CLIENT_ID={args.id}")
        print(f"  FORGE_CLIENT_SECRET={args.secret}")
        print(f"\nUpdate bim.html line 224:")
        print(f"  const FORGE_URN = '{b64_urn}';")

    print()


if __name__ == "__main__":
    main()
