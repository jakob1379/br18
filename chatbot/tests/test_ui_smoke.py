"""Browser smoke test of the chat window against the mock stack.

Starts ``tests/smoke_server.py`` (strict Zensical build + production CSP + BFF in
``UPSTREAM_MODE=mock`` + the built window) on free ports and runs ``node ui/tests/smoke.mjs`` with
the Chromium that ``CHROMIUM_PATH`` names. Skips when Node, Chromium, ``ui/node_modules`` or
``ui/dist`` is missing - unless ``LEGALBOT_REQUIRE_SMOKE=1`` is set (do that in CI and before
merging): then a missing prerequisite is a failure.

Set ``LEGALBOT_SMOKE_SCREENSHOTS=DIR`` to also save screenshots.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "ui"
REQUIRED = os.environ.get("LEGALBOT_REQUIRE_SMOKE", "") not in ("", "0")


def _missing() -> str:
    if shutil.which("node") is None:
        return "node is not installed"
    if not Path(os.environ.get("CHROMIUM_PATH", "")).is_file():
        return "CHROMIUM_PATH names no browser"
    if not (UI / "node_modules" / "playwright-core").is_dir():
        return "ui/node_modules is missing (npm ci)"
    if not (UI / "dist" / "legalbot.js").is_file():
        return "ui/dist is missing (npm run build)"
    return ""


def _free_ports(count: int) -> list[str]:
    sockets = [socket.create_server(("127.0.0.1", 0)) for _ in range(count)]
    ports = [str(sock.getsockname()[1]) for sock in sockets]
    for sock in sockets:
        sock.close()
    return ports


def test_chat_window_in_chromium(tmp_path: Path) -> None:
    if reason := _missing():
        if REQUIRED:
            pytest.fail(f"LEGALBOT_REQUIRE_SMOKE is set, but {reason}")
        pytest.skip(reason)

    port, bff_port = _free_ports(2)
    command = [sys.executable, str(ROOT / "tests" / "smoke_server.py"), "--port", port]
    server = subprocess.Popen(
        [*command, "--bff-port", bff_port, "--workdir", str(tmp_path)],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        assert server.stdout is not None
        ready = next((line.split()[1] for line in server.stdout if line.startswith("READY ")), "")
        assert ready, "smoke server did not start"
        result = subprocess.run(
            ["node", str(UI / "tests" / "smoke.mjs"), ready],
            capture_output=True,
            text=True,
            timeout=600,
            check=False,
        )
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
    print(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
