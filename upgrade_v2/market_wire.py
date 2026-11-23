"""Giao thức SYNC/Avro đối chiếu NeoInvestSDK 0.2.5, stock_stream/client.py."""
import base64
import hashlib
import json
import threading
import time
import zlib

import avro.schema
from websocket import ABNF, WebSocketException, WebSocketTimeoutException

SYNC_ID = 101
STOCK_INFO_ID = 3

def read_binary(ws, seconds, phase, on_ping=None):
    """Chờ dữ liệu nhị phân với hạn tổng, kể cả khi có PING liên tục."""
    started = time.monotonic()
    expired = threading.Event()
    pings = 0

    def stop_waiting():
        expired.set()
        ws.abort()

    watchdog = threading.Timer(seconds, stop_waiting)
    watchdog.daemon = True
    watchdog.start()
    try:
        while True:
            remaining = seconds - (time.monotonic() - started)
            if expired.is_set() or remaining <= 0:
                raise TimeoutError(phase)
            ws.settimeout(remaining)
            try:
                opcode, payload = ws.recv_data(control_frame=True)
            except WebSocketTimeoutException:
                raise TimeoutError(phase) from None
            except (WebSocketException, OSError):
                if expired.is_set():
                    raise TimeoutError(phase) from None
                raise
            if expired.is_set() or time.monotonic() - started >= seconds:
                raise TimeoutError(phase)
            if opcode == ABNF.OPCODE_CLOSE:
                raise ConnectionError("May chu da dong ket noi.")
            if opcode == ABNF.OPCODE_PING:
                pings += 1
                if on_ping is not None:
                    on_ping()
                if pings <= 2:
                    print(f"[{phase}] PING (thu vien tu dap PONG)", flush=True)
            elif opcode == ABNF.OPCODE_BINARY and payload:
                return payload
            elif opcode == ABNF.OPCODE_TEXT:
                # Chỉ ghi nhận loại khung để log có thể chia sẻ an toàn.
                print(f"[{phase}] Nhan khung TEXT; dang cho du lieu BINARY.", flush=True)
    finally:
        watchdog.cancel()
        watchdog.join()


def sync_schemas(ws, timeout=30):
    """Yêu cầu schema mới, xác nhận SHA1 và chờ byte xác nhận của máy chủ."""
    deadline = time.monotonic() + timeout
    ws.send(json.dumps({"type": "sync", "data": ""}))
    print(f"Da gui SYNC. Cho schema toi da {timeout:.1f} giay...", flush=True)
    schemas = None
    schema_json = None
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("SYNC")
        packet = read_binary(ws, remaining, "SYNC")
        if packet[0] != SYNC_ID:
            continue
        payload = packet[1:]
        if payload == b"\x00":
            if schemas is None:
                raise ValueError("May chu xac nhan SYNC nhung chua gui schema moi.")
            print(f"SYNC THANH CONG - Da nap {len(schemas)} schema.", flush=True)
            return schemas, schema_json
        schema_json = zlib.decompress(base64.b64decode(payload, validate=True)).decode("utf-8")
        definitions = json.loads(schema_json)
        if not isinstance(definitions, dict):
            raise ValueError("Cau truc schema khong phai dictionary.")
        schemas = {}
        for schema_id, definition in definitions.items():
            text = definition if isinstance(definition, str) else json.dumps(definition)
            schemas[int(schema_id)] = avro.schema.parse(text)
        if STOCK_INFO_ID not in schemas:
            raise ValueError("Khong co schema stockInfo ID 3 nhu SDK 0.2.5.")
        print("Da nhan schema, gui xac nhan...", flush=True)
        # Hash tính trên đúng payload nén mà máy chủ gửi, theo SDK.
        schema_hash = hashlib.sha1(payload).hexdigest()
        ws.send(json.dumps({"type": "sync", "data": schema_hash}))
