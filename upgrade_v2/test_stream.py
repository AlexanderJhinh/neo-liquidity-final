"""Máy chủ WebSocket nội bộ mô phỏng, không kết nối NEO trong kiểm thử."""
import base64
import contextlib
import hashlib
import io
import json
import socket
import tempfile
import threading
import time
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch

import avro.io
import avro.schema
from websocket import ABNF, WebSocket, WebSocketException

import collector
import collect_rest
from market_wire import read_binary
from storage import read_health, read_history
from test_finance import quote


def send_frame(peer, value, opcode=ABNF.OPCODE_BINARY):
    frame = ABNF.create_frame(value, opcode)
    frame.mask = 0
    peer.sendall(frame.format())


class StreamChecks(unittest.TestCase):
    def make_pair(self):
        client_socket, server_socket = socket.socketpair()
        client = WebSocket(enable_multithread=True)
        client.sock = client_socket
        client.connected = True
        server = WebSocket(enable_multithread=True)
        server.sock = server_socket
        server.connected = True
        server.settimeout(2)
        self.addCleanup(client.shutdown)
        self.addCleanup(server.shutdown)
        return client, server, server_socket

    def test_total_deadline_with_repeated_pings(self):
        client, _, peer = self.make_pair()
        stop = threading.Event()
        self.addCleanup(stop.set)

        def send_pings():
            while not stop.wait(.01):
                try:
                    send_frame(peer, b"alive", ABNF.OPCODE_PING)
                except OSError:
                    return

        worker = threading.Thread(target=send_pings, daemon=True)
        worker.start()
        started = time.monotonic()
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(TimeoutError):
            read_binary(client, .2, "SYNC")
        self.assertLess(time.monotonic() - started, 1)
        stop.set()
        worker.join(1)

    def test_reconnect_sync_decode_repeat_and_save(self):
        client, server, peer = self.make_pair()
        sample = quote()
        fields = [{"name": "symbol", "type": "string"}] + [
            {"name": name, "type": ["null", "long"]} for name in sample if name != "symbol"
        ]
        schema = {"type": "record", "name": "StockInfo", "fields": fields}
        schema_text = json.dumps({"3": schema})
        compressed = base64.b64encode(zlib.compress(schema_text.encode()))
        parsed = avro.schema.parse(json.dumps(schema))
        stop = threading.Event()
        self.addCleanup(stop.set)
        errors = []

        def feed():
            try:
                self.assertEqual(json.loads(server.recv()), {"type": "sync", "data": ""})
                send_frame(peer, b"\x65" + compressed)
                self.assertEqual(json.loads(server.recv())["data"], hashlib.sha1(compressed).hexdigest())
                send_frame(peer, b"\x65\x00")
                self.assertEqual(json.loads(server.recv())["listId"], ["ACB", "MBB"])
                send_frame(peer, b"\x03\xff")
                for symbol in ("ACB", "ACB", "MBB"):
                    buffer = io.BytesIO()
                    avro.io.DatumWriter(parsed).write(quote(symbol), avro.io.BinaryEncoder(buffer))
                    send_frame(peer, b"\x03" + buffer.getvalue())
                stop.wait(2)
            except BaseException as error:
                errors.append(error)

        worker = threading.Thread(target=feed, daemon=True)
        worker.start()
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            path = Path(folder) / "stream.db"
            with patch.object(collector, "create_connection", side_effect=[WebSocketException("test"), client]), patch.object(collector.time, "sleep"):
                result = collector.run(path, ("ACB", "MBB"), .7, max_retries=1)
            self.assertEqual(result, 0)
            health = read_health(path)
            self.assertEqual(health["saved"], 3)
            self.assertEqual(health["repeated"], 1)
            self.assertEqual(health["malformed"], 1)
            self.assertEqual(health["reconnects"], 1)
            self.assertEqual(len(read_history(path, "WebSocket", "ACB")[0]), 2)
            self.assertEqual(len(read_history(path, "WebSocket", "MBB")[0]), 1)
        stop.set()
        worker.join(2)
        if errors:
            raise errors[0]

    def test_rest_batch_five_symbols_and_no_secret_output(self):
        from unittest.mock import Mock
        login = Mock(status_code=200)
        login.json.return_value = {"data": {"access_token": "TEST_TOKEN_SECRET"}}
        market = Mock(status_code=200)
        market.json.return_value = {"status": 1, "data": {"content": [quote(symbol) for symbol in collect_rest.SYMBOLS]}}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "rest.db"
            with patch.object(collect_rest, "DB_PATH", path), patch("builtins.input", return_value="TEST_USER"), patch.object(collect_rest, "getpass", return_value="TEST_PASSWORD"), patch.object(collect_rest.requests, "post", return_value=login), patch.object(collect_rest.requests, "get", return_value=market) as get, contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(collect_rest.main(), 0)
            self.assertEqual(get.call_count, 1)
            for symbol in collect_rest.SYMBOLS:
                self.assertEqual(len(read_history(path, "REST", symbol)[0]), 1)
            for secret in ("TEST_TOKEN_SECRET", "TEST_USER", "TEST_PASSWORD"):
                self.assertNotIn(secret, output.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)

