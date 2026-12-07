"""Post-cutover validation: DNS points at Azure, ports answer, HTTP endpoints are healthy.

python -m migtool.validate checks.json
"""

from __future__ import annotations

import json
import socket
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Result:
    check: str
    ok: bool
    detail: str


def check_dns(name: str, expected_ip: str) -> Result:
    try:
        ips = {info[4][0] for info in socket.getaddrinfo(name, None, socket.AF_INET)}
    except socket.gaierror as exc:
        return Result(f"dns {name}", False, str(exc))
    return Result(f"dns {name}", expected_ip in ips, f"resolves to {sorted(ips)}, expected {expected_ip}")


def check_port(host: str, port: int, timeout: float = 3.0) -> Result:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return Result(f"tcp {host}:{port}", True, "open")
    except OSError as exc:
        return Result(f"tcp {host}:{port}", False, str(exc))


def check_http(url: str, expect_status: int = 200, timeout: float = 5.0) -> Result:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:  # noqa: S310 - URLs come from the operator
            return Result(f"http {url}", resp.status == expect_status, f"HTTP {resp.status}")
    except Exception as exc:  # noqa: BLE001 - report any failure as a failed check
        return Result(f"http {url}", False, str(exc))


def run_checks(spec: dict) -> list[Result]:
    results = [check_dns(d["name"], d["expected_ip"]) for d in spec.get("dns", [])]
    results += [check_port(p["host"], int(p["port"])) for p in spec.get("ports", [])]
    results += [check_http(h["url"], int(h.get("status", 200))) for h in spec.get("http", [])]
    return results


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if len(args) != 1:
        print("usage: python -m migtool.validate checks.json")
        return 2
    results = run_checks(json.loads(Path(args[0]).read_text()))
    for r in results:
        print(f"[{'PASS' if r.ok else 'FAIL'}] {r.check}: {r.detail}")
    failed = sum(not r.ok for r in results)
    print(f"{len(results) - failed}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
