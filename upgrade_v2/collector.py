"""Thu stockInfo nhiều mã, ghi bản tin gốc và tái kết nối có giới hạn."""
import argparse
import json
import sqlite3
import time
import uuid
import zlib
from contextlib import closing
from io import BytesIO

import avro.io
import avro.schema
from websocket import WebSocketException, create_connection

from market_wire import STOCK_INFO_ID, read_binary, sync_schemas
from settings import DB_PATH, STREAM_URL, SYMBOLS
from storage import initialize, now_text, save_schema, save_stream, write_health


def decode_stock(packet, schemas, symbols):
    if packet[0] != STOCK_INFO_ID:
        return None
    buffer = BytesIO(packet[1:])
    record = avro.io.DatumReader(schemas[STOCK_INFO_ID]).read(avro.io.BinaryDecoder(buffer))
    if buffer.read():
        raise ValueError("Con byte thua sau ban ghi Avro")
    if not isinstance(record, dict) or record.get("symbol") not in symbols:
        return None
    json.dumps(record, allow_nan=False)
    return record


def run(path, symbols, seconds, max_retries=3):
    initialize(path)
    state = {
        "status": "starting", "started_at": now_text(), "symbols": list(symbols),
        "saved": 0, "repeated": 0, "malformed": 0, "other": 0,
        "reconnects": 0, "per_symbol": {s: 0 for s in symbols},
        "last_record_at": None, "last_error": None,
    }
    run_id = uuid.uuid4().hex
    deadline = time.monotonic() + seconds
    last_hashes = {}
    failures = 0
    exit_code = 0
    with closing(sqlite3.connect(path, timeout=5)) as db:
        write_health(db, run_id, state)
        try:
            while time.monotonic() < deadline:
                ws = None
                try:
                    state["status"] = "connecting"
                    write_health(db, run_id, state)
                    ws = create_connection(STREAM_URL, timeout=min(15, deadline - time.monotonic()), enable_multithread=True)
                    state["status"] = "syncing"
                    write_health(db, run_id, state)
                    schemas, schema_json = sync_schemas(ws, min(30, max(.01, deadline - time.monotonic())))
                    schema_hash = save_schema(db, schema_json)
                    ws.send(json.dumps({"type": "sub", "channel": "stockInfo", "listId": list(symbols)}))
                    print("Da dang ky:", ", ".join(symbols), flush=True)
                    state["status"] = "collecting"
                    write_health(db, run_id, state)
                    while time.monotonic() < deadline:
                        try:
                            packet = read_binary(ws, deadline - time.monotonic(), "STOCK",
                                                 on_ping=lambda: write_health(db, run_id, state))
                        except TimeoutError:
                            break
                        try:
                            record = decode_stock(packet, schemas, symbols)
                        except (ValueError, TypeError, EOFError, AssertionError, OverflowError, avro.schema.AvroException):
                            state["malformed"] += 1
                            write_health(db, run_id, state)
                            continue
                        if record is None:
                            state["other"] += 1
                            continue
                        received, digest = save_stream(db, record, packet, schema_hash, packet[0])
                        symbol = record["symbol"]
                        if last_hashes.get(symbol) == digest:
                            state["repeated"] += 1
                        last_hashes[symbol] = digest
                        # Vẫn giữ bản tin gốc lặp; phân tích lịch sử chuẩn hóa một mẫu/phút.
                        state["saved"] += 1
                        state["per_symbol"][symbol] += 1
                        state["last_record_at"] = received
                        write_health(db, run_id, state)
                        if state["saved"] <= 5 or state["saved"] % 100 == 0:
                            print(f"DA LUU {state['saved']} | {symbol} | {received}", flush=True)
                    break
                except (WebSocketException, OSError, TimeoutError, ValueError, zlib.error, avro.schema.AvroException) as error:
                    failures += 1
                    state["last_error"] = type(error).__name__
                    remaining = deadline - time.monotonic()
                    if failures > max_retries or remaining <= 0:
                        state["status"] = "error"
                        exit_code = 1
                        print("Dung sau loi ket noi/giao thuc:", type(error).__name__, flush=True)
                        break
                    state["status"] = "reconnecting"
                    state["reconnects"] += 1
                    write_health(db, run_id, state)
                    delay = min(2 ** (failures - 1), remaining)
                    print(f"Thu ket noi lai sau {delay:.1f}s (lan {state['reconnects']}).", flush=True)
                    time.sleep(delay)
                finally:
                    if ws is not None:
                        ws.shutdown()
            if state["status"] != "error":
                state["status"] = "completed"
        except KeyboardInterrupt:
            state["status"] = "cancelled"
            exit_code = 130
            print("\nDa dung theo yeu cau nguoi dung.", flush=True)
        except sqlite3.Error as error:
            state["status"] = "error"
            state["last_error"] = type(error).__name__
            exit_code = 1
            print("Loi luu SQLite:", type(error).__name__, flush=True)
        finally:
            try:
                write_health(db, run_id, state)
            except sqlite3.Error:
                print("Khong ghi duoc trang thai cuoi vao SQLite.", flush=True)
                exit_code = 1
            print("Ket qua:", json.dumps(state, ensure_ascii=False), flush=True)
            print("SQLite:", path, flush=True)
    return exit_code


def main():
    parser = argparse.ArgumentParser(description="Thu NEO Market Stream cho 5 co phieu ngan hang")
    parser.add_argument("--seconds", type=int, default=300)
    parser.add_argument("--symbols", nargs="+", choices=SYMBOLS, default=list(SYMBOLS))
    args = parser.parse_args()
    if not 1 <= args.seconds <= 28800:
        parser.error("--seconds phai tu 1 den 28800")
    try:
        return run(DB_PATH, tuple(dict.fromkeys(args.symbols)), args.seconds)
    except sqlite3.Error as error:
        print("Khong khoi tao/mo duoc SQLite:", type(error).__name__, flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

