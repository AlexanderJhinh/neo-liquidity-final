"""SQLite tương thích các bảng của bản ACB trước đây."""
import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone

VN_TIME = timezone(timedelta(hours=7))
TABLES = {"REST": "rest_snapshots", "WebSocket": "stream_snapshots"}


def now_text():
    return datetime.now(VN_TIME).isoformat(timespec="microseconds")


def initialize(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=5)) as db:
        db.execute("PRAGMA journal_mode=WAL")
        with db:
            db.execute("""CREATE TABLE IF NOT EXISTS rest_snapshots (
                id INTEGER PRIMARY KEY, received_at TEXT NOT NULL,
                symbol TEXT NOT NULL, market_json TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS stream_schemas (
                schema_hash TEXT PRIMARY KEY, schema_json TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS stream_snapshots (
                id INTEGER PRIMARY KEY, received_at TEXT NOT NULL, symbol TEXT NOT NULL,
                schema_hash TEXT NOT NULL, schema_id INTEGER NOT NULL,
                market_json TEXT NOT NULL, raw_packet BLOB NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS collector_runs (
                run_id TEXT PRIMARY KEY, updated_at TEXT NOT NULL, state_json TEXT NOT NULL)""")
            for table in TABLES.values():
                db.execute(f"CREATE INDEX IF NOT EXISTS idx_{table}_symbol ON {table}(symbol, id)")


def save_schema(db, schema_json):
    digest = hashlib.sha256(schema_json.encode("utf-8")).hexdigest()
    with db:
        db.execute("INSERT OR IGNORE INTO stream_schemas VALUES (?, ?)", (digest, schema_json))
    return digest


def save_stream(db, record, packet, schema_hash, schema_id):
    received = now_text()
    payload = json.dumps(record, ensure_ascii=False, sort_keys=True, allow_nan=False)
    with db:
        db.execute("""INSERT INTO stream_snapshots
            (received_at, symbol, schema_hash, schema_id, market_json, raw_packet)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (received, record["symbol"], schema_hash, schema_id, payload, packet))
    return received, hashlib.sha256(payload.encode("utf-8")).hexdigest()


def write_health(db, run_id, state):
    with db:
        db.execute("INSERT OR REPLACE INTO collector_runs VALUES (?, ?, ?)",
                   (run_id, now_text(), json.dumps(state, ensure_ascii=False)))


def history_dates(path, source, symbols):
    """Danh mục ngày từ toàn bảng; SQLite đổi timestamp có offset sang UTC+7."""
    table = TABLES[source]
    symbols = tuple(symbols)
    if not symbols:
        return []
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=3)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
            return []
        placeholders = ",".join("?" for _ in symbols)
        rows = db.execute(f"SELECT DISTINCT date(received_at, '+7 hours') AS day FROM {table} "
                          f"WHERE symbol IN ({placeholders}) AND day IS NOT NULL ORDER BY day DESC", symbols).fetchall()
    return [row[0] for row in rows]


def read_history(path, source, symbol, limit=10000, allow_demo=False, day=None):
    """day được lọc trong SQL trước LIMIT. App dùng limit=None để đọc đủ ngày."""
    table = TABLES[source]
    if day is not None:
        # Chỉ nhận YYYY-MM-DD; tham số truy vấn không nối trực tiếp vào SQL.
        if datetime.strptime(day, "%Y-%m-%d").date().isoformat() != day:
            raise ValueError("Ngay phai co dang YYYY-MM-DD")
    if limit is not None and (isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0):
        raise ValueError("limit phai la so nguyen duong hoac None")
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=3)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
            return [], 0
        query = f"SELECT id, received_at, market_json FROM {table} WHERE symbol=?"
        parameters = [symbol]
        if day is not None:
            query += " AND date(received_at, '+7 hours')=?"
            parameters.append(day)
        query += " ORDER BY id DESC"
        if limit is not None:
            query += " LIMIT ?"
            parameters.append(limit)
        rows = db.execute(query, parameters).fetchall()
    valid = []
    invalid = 0
    for row_id, timestamp, payload in rows:
        try:
            received = datetime.fromisoformat(timestamp)
            record = json.loads(payload)
            if received.tzinfo is None or received.utcoffset() is None:
                raise ValueError("Thieu mui gio")
            if not isinstance(record, dict) or record.get("symbol") != symbol:
                raise ValueError("Sai ma")
            if record.get("synthetic") and not allow_demo:
                raise ValueError("Du lieu mo phong trong nguon that")
            valid.append({"id": row_id, "received": received.astimezone(VN_TIME), "stock": record})
        except (ValueError, TypeError, OverflowError):
            invalid += 1
    valid.sort(key=lambda row: (row["received"], row["id"]))
    return valid, invalid


def read_health(path):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=3)) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='collector_runs'").fetchone():
            return None
        row = db.execute("SELECT updated_at, state_json FROM collector_runs ORDER BY updated_at DESC LIMIT 1").fetchone()
    if not row:
        return None
    state = json.loads(row[1])
    if not isinstance(state, dict) or not isinstance(state.get("status"), str):
        raise ValueError("Nhat ky bo thu sai cau truc")
    updated = datetime.fromisoformat(row[0])
    if updated.tzinfo is None or updated.utcoffset() is None:
        raise ValueError("Nhat ky bo thu thieu mui gio")
    state["updated_at"] = row[0]
    return state

