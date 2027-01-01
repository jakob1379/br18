"""Browser smoke test of the chat widget (Deep Chat glue) against the mock stack.

Starts ``tests/widget/smoke_server.py`` (strict Zensical build + production CSP + BFF in
``UPSTREAM_MODE=mock``) on a free port and runs ``node tests/widget/smoke.mjs`` with Playwright's
Chromium. Skips when zensical, Node, the ``playwright`` package or Chromium is unavailable - unless
``LEGALBOT_REQUIRE_SMOKE=1`` is set (do that in CI and before merging): then a missing prerequisite
is a failure, so the XSS/CSP/lazy-load checks cannot silently stop running.

Set ``LEGALBOT_SMOKE_SCREENSHOT=/path/to/file.png`` to also save a deviceScaleFactor-2 screenshot of
the open panel with a cited answer.
"""

from __future__ import annotations

import importlib.util
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path
from typing import NoReturn

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKIP = 77  # smoke.mjs: Playwright or Chromium unavailable
REQUIRED = os.environ.get("LEGALBOT_REQUIRE_SMOKE", "") not in ("", "0")


def _skip(reason: str) -> NoReturn:
    if REQUIRED:
        pytest.fail(f"LEGALBOT_REQUIRE_SMOKE is set, but {reason}")
    pytest.skip(reason)


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port: int = sock.getsockname()[1]
        return port


def test_widget_in_chromium(tmp_path: Path) -> None:
    if importlib.util.find_spec("zensical") is None:
        _skip("zensical is not installed")
    node = shutil.which("node")
    if node is None:
        _skip("node is not installed")
    probe = subprocess.run(
        [node, "-e", "require.resolve('playwright')"], capture_output=True, text=True, check=False
    )
    if probe.returncode != 0:
        _skip("the playwright npm package is not installed")

    port = _free_port()
    server = subprocess.Popen(
        [
            sys.executable,
            str(ROOT / "tests" / "widget" / "smoke_server.py"),
            "--port",
            str(port),
            "--workdir",
            str(tmp_path),
        ],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        assert server.stdout is not None
        ready = ""
        for line in server.stdout:  # the site build takes a few seconds
            if line.startswith("READY "):
                ready = line.split()[1]
                break
        assert ready, "smoke server did not start"
        command = [node, str(ROOT / "tests" / "widget" / "smoke.mjs"), ready]
        if shot := os.environ.get("LEGALBOT_SMOKE_SCREENSHOT"):
            command.append(shot)
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, timeout=600, check=False)
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
    if result.returncode == SKIP:
        _skip(result.stdout.strip())
    assert result.returncode == 0, result.stdout + result.stderr
    assert "0 failed" in result.stdout
