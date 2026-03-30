#!/usr/bin/env python3

from __future__ import annotations

from pathlib import Path

from source_langs import compile_wsasm_to_ws


ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "false_vm.wsasm"
OUTPUT = ROOT / "false_vm.ws"


def main() -> int:
    source = INPUT.read_text(encoding="utf-8")
    compiled = compile_wsasm_to_ws(source)
    OUTPUT.write_text(compiled, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
