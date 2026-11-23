"""Lấy một lượt REST cho 5 mã và lưu cùng thời điểm nhận phản hồi."""
import json
import sqlite3
import re
import shutil
import subprocess
import time
from contextlib import closing
from getpass import getpass
from urllib.parse import urlencode

import requests

from settings import AUTH_URL, DB_PATH, REST_URL, SYMBOLS
from storage import initialize, now_text


def read_json(response):
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def show_error(body, secrets):
    """Chi hien ma va thong diep loi da che; khong in body hay data."""
    for field in ("status", "code", "message", "error", "error_description"):
        value = body.get(field)
        if not isinstance(value, (str, int, float, bool)):
            continue
        value = str(value)
        for secret in sorted((s for s in secrets if s), key=len, reverse=True):
            value = value.replace(secret, "[DA CHE]")
        value = re.sub(r"\b[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b", "[TOKEN DA CHE]", value)
        value = re.sub(r"[\r\n\x00-\x1f\x7f]", " ", value)
        print(field + ":", value[:350])


def curl_value(value):
    if any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError("Control character in cURL configuration")
    return '"' + value.replace('\\', '\\\\').replace('"', '\\"') + '"'


def curl_market(headers, params):
    """Cung URL/token/params qua cURL; token chi truyen stdin, khong tren dong lenh."""
    executable = shutil.which("curl.exe") or shutil.which("curl")
    if not executable:
        print("Khong tim thay cURL; giu nguyen ket qua Requests.")
        return None
    url = REST_URL + "?" + urlencode(params)
    config = ["silent", "show-error", "connect-timeout = 10", "max-time = 30",
              'proto = "=https"', 'request = "GET"', "url = " + curl_value(url)]
    config.extend("header = " + curl_value(name + ": " + value) for name, value in headers.items())
    config.append('write-out = "\\n%{http_code}"')
    try:
        result = subprocess.run([executable, "--disable", "--config", "-"],
                                input="\n".join(config) + "\n", capture_output=True,
                                text=True, encoding="utf-8", errors="replace", timeout=35)
    except (OSError, subprocess.TimeoutExpired):
        print("cURL khong hoan tat; khong in stderr hoac cau hinh chua token.")
        return None
    if result.returncode != 0:
        print("cURL loi ket noi, exit code:", result.returncode)
        return None
    raw, separator, status = result.stdout.rpartition("\n")
    if not separator or not re.fullmatch(r"[0-9]{3}", status.strip()):
        print("cURL khong tra HTTP status nhu du kien.")
        return None
    try:
        body = json.loads(raw)
    except ValueError:
        body = {}
    return int(status.strip()), body if isinstance(body, dict) else {}


def main():
    print("BO THU REST - ban doi chieu tai lieu va cURL; chi doc du lieu thi truong.")
    username = input("Ten dang nhap VPBankS: ").strip()
    password = getpass("Mat khau (an ky tu): ")
    if not username or not password:
        print("Chua nhap du thong tin.")
        return 1
    headers = {"x-device": "neo-liquidity-local", "x-devicetype": "chrome"}
    try:
        response = requests.post(AUTH_URL, json={"username": username, "password": password},
                                 headers=headers, timeout=20, allow_redirects=False)
        print("HTTP dang nhap:", response.status_code)
        if response.status_code != 200:
            show_error(read_json(response), (username, password))
            return 1
        body = read_json(response)
        if body.get("status") == 0:
            show_error(body, (username, password))
            return 1
        data = body.get("data") if isinstance(body, dict) else None
        token = data.get("access_token") if isinstance(data, dict) else None
        if not isinstance(token, str) or not token.strip():
            print("Chua nhan token hop le.")
            return 1
        token = token.strip()
        if token.lower().startswith("bearer "):
            token = token[7:].strip()
        if not token or any(c.isspace() for c in token):
            print("Token co dinh dang khong hop le; khong gui yeu cau thi truong.")
            return 1
        secrets = (username, password, token)
        headers["Authorization"] = f"Bearer {token}"
        headers["Accept"] = "application/json"
        params = {"marketCode": "HOSE", "symbols": ",".join(SYMBOLS),
                  "stockType": "ST", "pageNo": 1, "pageSize": 50}
        response = requests.get(REST_URL, headers=headers,
                                params=params,
                                timeout=20, allow_redirects=False)
        print("HTTP thi truong:", response.status_code)
        body = read_json(response)
        status = response.status_code
        if status == 401:
            show_error(body, secrets)
            print("Thu dung 1 lan bang cURL voi cung token, header va tham so...")
            time.sleep(0.3)
            alternative = curl_market(headers, params)
            if alternative is not None:
                status, body = alternative
                print("HTTP thi truong qua cURL:", status)
                if status == 401:
                    show_error(body, secrets)
                    print("Ca Requests va cURL deu bi 401; chua xac dinh dieu kien xac thuc bi tu choi.")
                    print("Khong ghi SQLite. Khong tu doi endpoint, IP, DNS hay thu lai lien tuc.")
                    return 1
        if status != 200:
            show_error(body, secrets)
            return 1
        if not isinstance(body, dict) or body.get("status") != 1:
            print("NEO chua bao thanh cong.")
            show_error(body, secrets)
            return 1
        data = body.get("data")
        records = data.get("content") if isinstance(data, dict) else None
        if not isinstance(records, list):
            print("Cau truc content khong nhu du kien.")
            return 1
        received = now_text()
        rows = []
        seen = set()
        for record in records:
            if isinstance(record, dict) and record.get("symbol") in SYMBOLS and record["symbol"] not in seen:
                payload = json.dumps(record, ensure_ascii=False, allow_nan=False)
                rows.append((received, record["symbol"], payload))
                seen.add(record["symbol"])
        if not rows:
            print("Khong co ma nao trong danh sach yeu cau.")
            return 2
        initialize(DB_PATH)
        with closing(sqlite3.connect(DB_PATH, timeout=5)) as db:
            with db:
                db.executemany("INSERT INTO rest_snapshots (received_at, symbol, market_json) VALUES (?, ?, ?)", rows)
        print("DA LUU REST:", ", ".join(sorted(seen)))
        print("Chua nhan duoc:", ", ".join(sorted(set(SYMBOLS) - seen)) or "Khong")
        print("SQLite:", DB_PATH)
        return 0
    except (requests.exceptions.RequestException, ValueError, sqlite3.Error) as error:
        print("Loi:", type(error).__name__)
        return 1
    except KeyboardInterrupt:
        print("\nDa dung.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
