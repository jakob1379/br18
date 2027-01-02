"""Static file server for the demos: ``python -m http.server`` plus what the chat window needs.

The site folder is only read. Directory listings and files outside it (symlinks) are refused.

* ``--chat-tag`` is added once before ``</body>`` of every HTML page on its way out;
* ``--csp`` sends the policy of a ``scripts/csp_header.py`` snippet, minus
  ``upgrade-insecure-requests`` because this server speaks plain HTTP.

Usage: ``python3 scripts/serve_static.py PORT --bind 127.0.0.1 --directory DIR``. Standard library only.
"""

from __future__ import annotations

import argparse
import functools
import io
import os
import re
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, BinaryIO

_BODY_END = re.compile(rb"</body\s*>", re.IGNORECASE)


def inject(page: bytes, tag: str) -> bytes:
    snippet = tag.encode()
    if snippet in page:
        return page
    ends = list(_BODY_END.finditer(page))
    at = ends[-1].start() if ends else len(page)
    return page[:at] + snippet + page[at:]


def read_policy(snippet: Path) -> str:
    match = re.search(r'Content-Security-Policy "([^"]+)"', snippet.read_text(encoding="utf-8"))
    if match is None:
        raise ValueError(f"no Content-Security-Policy in {snippet}")
    return "; ".join(d for d in match.group(1).split("; ") if d != "upgrade-insecure-requests")


class Handler(SimpleHTTPRequestHandler):
    def __init__(
        self,
        *args: Any,
        directory: str,
        chat_tag: str = "",
        policy: str = "",
        **kwargs: Any,
    ) -> None:
        self.chat_tag, self.policy = chat_tag, policy
        super().__init__(*args, directory=directory, **kwargs)

    def send_head(self) -> io.BytesIO | BinaryIO | None:
        path = self.translate_path(self.path)
        if os.path.isdir(path) and self.path.split("?", 1)[0].endswith("/"):
            path = os.path.join(path, "index.html")
        if not Path(path).resolve().is_relative_to(Path(self.directory).resolve()):
            self.send_error(HTTPStatus.NOT_FOUND)
            return None
        is_page = path.endswith((".html", ".htm")) and os.path.isfile(path)
        if not (self.chat_tag and is_page):
            return super().send_head()
        body = inject(Path(path).read_bytes(), self.chat_tag)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        return io.BytesIO(body)

    def list_directory(self, path: str | os.PathLike[str]) -> None:
        self.send_error(HTTPStatus.NOT_FOUND)

    def end_headers(self) -> None:
        if self.policy:
            self.send_header("Content-Security-Policy", self.policy)
            self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0] if __doc__ else None)
    parser.add_argument("port", type=int)
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument("--directory", required=True)
    parser.add_argument("--chat-tag", default="")
    parser.add_argument("--csp", type=Path, default=None, help="snippet written by csp_header.py")
    args = parser.parse_args(argv)
    handler = functools.partial(
        Handler,
        directory=args.directory,
        chat_tag=args.chat_tag,
        policy=read_policy(args.csp) if args.csp else "",
    )
    with ThreadingHTTPServer((args.bind, args.port), handler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
