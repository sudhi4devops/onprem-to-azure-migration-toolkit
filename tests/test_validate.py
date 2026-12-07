import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from migtool.validate import check_dns, check_http, check_port, main


class Ok(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        self.send_response(200)
        self.end_headers()

    def log_message(self, *args):
        pass


def test_port_open_and_closed():
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen()
    port = srv.getsockname()[1]
    assert check_port("127.0.0.1", port).ok
    srv.close()
    assert not check_port("127.0.0.1", port, timeout=0.5).ok


def test_http_and_dns():
    httpd = HTTPServer(("127.0.0.1", 0), Ok)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    try:
        assert check_http(f"http://127.0.0.1:{httpd.server_port}/").ok
    finally:
        httpd.shutdown()
    assert check_dns("localhost", "127.0.0.1").ok
    assert not check_dns("localhost", "10.9.9.9").ok


def test_cli_exit_codes(tmp_path):
    spec = tmp_path / "c.json"
    spec.write_text('{"dns": [{"name": "localhost", "expected_ip": "127.0.0.1"}]}')
    assert main([str(spec)]) == 0
    spec.write_text('{"ports": [{"host": "127.0.0.1", "port": 1}]}')
    assert main([str(spec)]) == 1
    assert main([]) == 2
