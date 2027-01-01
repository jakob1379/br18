"""Static file server for the demos: ``python -m http.server`` plus what the chat widget needs.

* ``.mjs`` is served as ``text/javascript`` on every Python version (module scripts require a
  JavaScript MIME type);
* ``.mjs`` files and everything under ``/assets/vendor/`` carry ``Access-Control-Allow-Origin: *``:
  third-party pages import the widget's modules from the docs site, and module scripts are always
  fetched in CORS mode (the same matcher as ``@modules`` in deploy/Caddyfile).

Usage: ``python3 scripts/serve_static.py PORT --bind 127.0.0.1 --directory DIR``. Standard library only.
"""

from __future__ import annotations

import argparse
import functools
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


class Handler(SimpleHTTPRequestHandler):
    def guess_type(self, path: str | os.PathLike[str]) -> str:
        return "text/javascript" if os.fspath(path).endswith(".mjs") else super().guess_type(path)

    def end_headers(self) -> None:
        path = self.path.split("?", 1)[0]
        if path.endswith(".mjs") or path.startswith("/assets/vendor/"):
            self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0] if __doc__ else None)
    parser.add_argument("port", type=int)
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument("--directory", required=True)
    args = parser.parse_args(argv)
    handler = functools.partial(Handler, directory=args.directory)
    with ThreadingHTTPServer((args.bind, args.port), handler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
