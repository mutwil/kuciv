"""CLI entry point for the kuciv data pipeline."""

from __future__ import annotations

import argparse
import http.server
import os
import sys
import time

from .core import fetch as fetch_mod
from .core.paths import INTERIM, WEB
from .core.store import save_interim
from .sources import SOURCE_BY_ID, SOURCES


def cmd_fetch(names: list[str], force: bool = False) -> None:
    targets = [SOURCE_BY_ID[n] for n in names] if names else SOURCES
    for s in targets:
        t0 = time.time()
        print(f"[fetch] {s.id}")
        s.fetch(force=force)
        print(f"    done in {time.time()-t0:.1f}s")


def cmd_process(names: list[str], force: bool = False) -> None:
    targets = [SOURCE_BY_ID[n] for n in names] if names else SOURCES
    for s in targets:
        if not force and (INTERIM / f"{s.id}.json").exists():
            print(f"[process] {s.id} (cached)")
            continue
        t0 = time.time()
        print(f"[process] {s.id}")
        data = s.process()
        save_interim(s.id, data, vintage=data.get("vintage"))
        print(f"    done in {time.time()-t0:.1f}s")


def cmd_build(names: list[str], force: bool = False) -> None:
    from .build import BUILDERS
    targets = [(n, fn) for n, fn in BUILDERS if not names or n in names]
    for name, fn in targets:
        t0 = time.time()
        print(f"[build] {name}")
        fn()
        print(f"    done in {time.time()-t0:.1f}s")


def cmd_check() -> int:
    from .check import run_check
    return run_check()


def cmd_serve(port: int) -> None:
    os.chdir(WEB)
    class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()
    class FastHTTPServer(http.server.ThreadingHTTPServer):
        request_queue_size = 128
        allow_reuse_address = True
    print(f"serving web/ at http://127.0.0.1:{port}", flush=True)
    FastHTTPServer(("127.0.0.1", port), NoCacheHandler).serve_forever()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m pipeline")
    ap.add_argument("--offline", action="store_true")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("fetch", "process", "build", "run"):
        p = sub.add_parser(c)
        p.add_argument("names", nargs="*")
        p.add_argument("--force", action="store_true")
    sub.add_parser("check")
    sp = sub.add_parser("serve")
    sp.add_argument("--port", type=int, default=8767)
    args = ap.parse_args(argv)
    fetch_mod.OFFLINE = args.offline
    if args.cmd == "fetch":
        cmd_fetch(args.names, args.force)
    elif args.cmd == "process":
        cmd_process(args.names, args.force)
    elif args.cmd == "build":
        cmd_build(args.names, args.force)
    elif args.cmd == "run":
        cmd_fetch(args.names, args.force)
        cmd_process(args.names, args.force)
        cmd_build([], args.force)
        return cmd_check()
    elif args.cmd == "check":
        return cmd_check()
    elif args.cmd == "serve":
        cmd_serve(args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
