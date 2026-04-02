#!/usr/bin/env python3
"""Prototype: Whitespace -> FALSE -> FRACTRAN.

The executable chain is:

  Python host
    interprets
  a fixed raw Whitespace program
    that interprets
  a fixed raw FALSE program
    that interprets
  a FRACTRAN program

The fixed runtime artifacts are concrete Whitespace and FALSE source files.
The current chain path also passes raw FRACTRAN source through the FALSE layer.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import subprocess
from typing import Any

from source_langs import (
    FALSE_LOCAL_COUNT,
    FALSE_OPCODES,
    FALSE_VAR_INDEX,
    compile_wsasm_to_ws,
    compile_false_file,
)


ROOT = Path(__file__).resolve().parent
PROGRAMS = ROOT / "programs"
WS_VM = ROOT / "false_vm.ws"
WS_VM_ASM = ROOT / "false_vm.wsasm"
FALSE_VM = ROOT / "fractran_vm.false"
FALSE_TRACE_VM = ROOT / "fractran_trace_vm.false"


WS_OPS = {
    "push",
    "gload",
    "gstore",
    "dup",
    "swap",
    "pop",
    "add",
    "sub",
    "mul",
    "div",
    "mod",
    "eq",
    "lt",
    "gt",
    "readarr",
    "writearr",
    "arrpush",
    "arrpop",
    "lenarr",
    "emit",
    "jump",
    "jz",
    "jnz",
    "halt",
}

WSASM_GLOBALS = ["ip", "op", "arg", "a", "b", "c", "d"]
WSASM_GLOBAL_INDEX = {name: index for index, name in enumerate(WSASM_GLOBALS)}
WSASM_ARRAYS = [
    "false_src",
    "f_locals",
    "f_stack",
    "call_ret",
    "call_end",
    "call_mode",
    "call_cond",
    "call_body",
    "frac_nums",
    "frac_dens",
    "frac_src",
    "block_end",
    "tok_kind",
    "tok_arg",
    "tok_next",
]
WSASM_ARRAY_INDEX = {name: index for index, name in enumerate(WSASM_ARRAYS)}
WSASM_OPCODES = {
    "push": 1,
    "gload": 2,
    "gstore": 3,
    "dup": 4,
    "swap": 5,
    "pop": 6,
    "add": 7,
    "sub": 8,
    "mul": 9,
    "div": 10,
    "mod": 11,
    "eq": 12,
    "lt": 13,
    "gt": 14,
    "readarr": 15,
    "writearr": 16,
    "arrpush": 17,
    "arrpop": 18,
    "lenarr": 19,
    "emit": 20,
    "jump": 21,
    "jz": 22,
    "jnz": 23,
    "halt": 24,
}

FALSE_TOKEN_KIND = {
    "?": 12,
    "#": 13,
    ".": 14,
    "\\": 15,
    "+": 16,
    "-": 17,
    "*": 18,
    "/": 19,
    ">": 20,
    "=": 21,
    "&": 22,
}
FALSE_INTRINSIC_KIND = {
    "l": 5,
    "n": 6,
    "d": 7,
    "p": 8,
    "c": 9,
    "u": 10,
    "v": 11,
}

@dataclass
class FractranProgram:
    name: str
    source_text: str
    numerators: list[int]
    denominators: list[int]


@lru_cache(maxsize=None)
def parse_wsasm(source: str) -> tuple[list[tuple[str, str | None]], dict[str, int]]:
    instructions: list[tuple[str, str | None]] = []
    labels: dict[str, int] = {}
    for raw in source.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.endswith(":"):
            labels[line[:-1].strip()] = len(instructions)
            continue
        parts = line.split()
        op = parts[0]
        if op not in WS_OPS:
            raise ValueError(f"Unknown MiniWhitespace opcode: {op}")
        arg = parts[1] if len(parts) > 1 else None
        instructions.append((op, arg))
    return instructions, labels


def ws_value(token: str | None, globals_: dict[str, int]) -> Any:
    if token is None:
        return None
    if token.lstrip("-").isdigit():
        return int(token)
    if token in globals_:
        return globals_[token]
    return token


@lru_cache(maxsize=None)
def compile_wsasm_runtime(source: str) -> tuple[list[int], list[int]]:
    instructions, labels = parse_wsasm(source)
    ops: list[int] = []
    args: list[int] = []
    for op, arg in instructions:
        ops.append(WSASM_OPCODES[op])
        if op == "push":
            args.append(int(arg))
        elif op in {"gload", "gstore"}:
            args.append(WSASM_GLOBAL_INDEX[str(arg)])
        elif op in {"readarr", "writearr", "arrpush", "arrpop", "lenarr"}:
            args.append(WSASM_ARRAY_INDEX[str(arg)])
        elif op in {"jump", "jz", "jnz"}:
            args.append(labels[str(arg)])
        else:
            args.append(0)
    return ops, args


def run_ws(program_source: str, env: dict[str, Any]) -> list[int]:
    ops, args = compile_wsasm_runtime(program_source)
    globals_list = [int(env.get("globals", {}).get(name, 0)) for name in WSASM_GLOBALS]
    arrays_dict = env["arrays"]
    arrays = [arrays_dict.setdefault(name, []) for name in WSASM_ARRAYS]
    output: list[int] = []
    stack: list[int] = []
    ip = 0

    while ip < len(ops):
        op = ops[ip]
        arg = args[ip]

        if op == 1:
            stack.append(arg)
            ip += 1
            continue
        if op == 2:
            stack.append(globals_list[arg])
            ip += 1
            continue
        if op == 3:
            globals_list[arg] = stack.pop()
            ip += 1
            continue
        if op == 4:
            stack.append(stack[-1])
            ip += 1
            continue
        if op == 5:
            a = stack.pop()
            b = stack.pop()
            stack.append(a)
            stack.append(b)
            ip += 1
            continue
        if op == 6:
            stack.pop()
            ip += 1
            continue
        if op == 7:
            b = stack.pop()
            a = stack.pop()
            stack.append(a + b)
            ip += 1
            continue
        if op == 8:
            b = stack.pop()
            a = stack.pop()
            stack.append(a - b)
            ip += 1
            continue
        if op == 9:
            b = stack.pop()
            a = stack.pop()
            stack.append(a * b)
            ip += 1
            continue
        if op == 10:
            b = stack.pop()
            a = stack.pop()
            stack.append(a // b)
            ip += 1
            continue
        if op == 11:
            b = stack.pop()
            a = stack.pop()
            stack.append(a % b)
            ip += 1
            continue
        if op == 12:
            b = stack.pop()
            a = stack.pop()
            stack.append(1 if a == b else 0)
            ip += 1
            continue
        if op == 13:
            b = stack.pop()
            a = stack.pop()
            stack.append(1 if a < b else 0)
            ip += 1
            continue
        if op == 14:
            b = stack.pop()
            a = stack.pop()
            stack.append(1 if a > b else 0)
            ip += 1
            continue
        if op == 15:
            arr = arrays[arg]
            stack.append(int(arr[stack.pop()]))
            ip += 1
            continue
        if op == 16:
            arr = arrays[arg]
            value = int(stack.pop())
            idx = int(stack.pop())
            if idx >= len(arr):
                arr.extend([0] * (idx + 1 - len(arr)))
            arr[idx] = value
            ip += 1
            continue
        if op == 17:
            arrays[arg].append(int(stack.pop()))
            ip += 1
            continue
        if op == 18:
            stack.append(int(arrays[arg].pop()))
            ip += 1
            continue
        if op == 19:
            stack.append(len(arrays[arg]))
            ip += 1
            continue
        if op == 20:
            output.append(int(stack.pop()))
            ip += 1
            continue
        if op == 21:
            ip = arg
            continue
        if op == 22:
            cond = int(stack.pop())
            ip = arg if cond == 0 else ip + 1
            continue
        if op == 23:
            cond = int(stack.pop())
            ip = arg if cond != 0 else ip + 1
            continue
        if op == 24:
            break
        raise RuntimeError(f"Unhandled compiled MiniWhitespace opcode: {op}")

    globals_out = env.setdefault("globals", {})
    for index, name in enumerate(WSASM_GLOBALS):
        globals_out[name] = globals_list[index]
    return output


def assemble_false(path: Path) -> tuple[list[int], list[int]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    cleaned: list[str] = []
    labels: dict[str, int] = {}
    pc = 0
    for raw in lines:
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.endswith(":"):
            labels[line[:-1].strip()] = pc
            continue
        cleaned.append(line)
        pc += 1

    ops: list[int] = []
    args: list[int] = []
    for line in cleaned:
        parts = line.split()
        opname = parts[0].lower()
        if opname not in FALSE_OPCODES:
            raise ValueError(f"Unknown MiniFALSE opcode: {opname}")
        arg = 0
        if len(parts) > 1:
            raw_arg = parts[1]
            if raw_arg in labels:
                arg = labels[raw_arg]
            else:
                arg = int(raw_arg)
        ops.append(FALSE_OPCODES[opname])
        args.append(arg)
    return ops, args


def run_false_direct(false_ops: list[int], false_args: list[int], n: int, frac: FractranProgram) -> list[int]:
    ip = 0
    stack: list[int] = []
    locals_ = [0] * FALSE_LOCAL_COUNT
    locals_[FALSE_VAR_INDEX["x"]] = n
    output: list[int] = []
    arrays = {
        0: [],
        1: [],
        2: [ord(char) for char in frac.source_text],
    }

    while True:
        op = false_ops[ip]
        arg = false_args[ip]
        if op == 0:
            return output
        if op == 1:
            stack.append(arg)
            ip += 1
            continue
        if op == 2:
            stack.append(locals_[arg])
            ip += 1
            continue
        if op == 3:
            locals_[arg] = stack.pop()
            ip += 1
            continue
        if op == 4:
            b = stack.pop()
            a = stack.pop()
            stack.append(a + b)
            ip += 1
            continue
        if op == 5:
            b = stack.pop()
            a = stack.pop()
            stack.append(a - b)
            ip += 1
            continue
        if op == 6:
            b = stack.pop()
            a = stack.pop()
            stack.append(a * b)
            ip += 1
            continue
        if op == 7:
            b = stack.pop()
            a = stack.pop()
            stack.append(a // b)
            ip += 1
            continue
        if op == 8:
            b = stack.pop()
            a = stack.pop()
            stack.append(a % b)
            ip += 1
            continue
        if op == 9:
            b = stack.pop()
            a = stack.pop()
            stack.append(1 if a == b else 0)
            ip += 1
            continue
        if op == 10:
            b = stack.pop()
            a = stack.pop()
            stack.append(1 if a < b else 0)
            ip += 1
            continue
        if op == 11:
            ip = arg
            continue
        if op == 12:
            cond = stack.pop()
            ip = arg if cond == 0 else ip + 1
            continue
        if op == 13:
            stack.append(len(arrays[arg]))
            ip += 1
            continue
        if op == 14:
            idx = stack.pop()
            stack.append(arrays[arg][idx])
            ip += 1
            continue
        if op == 15:
            output.append(stack.pop())
            ip += 1
            continue
        if op == 16:
            stack.append(stack[-1])
            ip += 1
            continue
        if op == 17:
            stack.pop()
            ip += 1
            continue
        if op == 18:
            a = stack.pop()
            b = stack.pop()
            stack.append(a)
            stack.append(b)
            ip += 1
            continue
        if op == 19:
            b = stack.pop()
            a = stack.pop()
            stack.append(1 if a > b else 0)
            ip += 1
            continue
        if op == 20:
            b = stack.pop()
            a = stack.pop()
            stack.append(1 if a != 0 and b != 0 else 0)
            ip += 1
            continue
        if op == 21:
            arrays[arg].append(stack.pop())
            ip += 1
            continue
        raise RuntimeError(f"Unknown MiniFALSE opcode {op}")


def run_false_trace_direct(false_ops: list[int], false_args: list[int], n: int, frac: FractranProgram, steps: int) -> list[int]:
    ip = 0
    stack: list[int] = []
    locals_ = [0] * FALSE_LOCAL_COUNT
    locals_[FALSE_VAR_INDEX["x"]] = n
    locals_[FALSE_VAR_INDEX["s"]] = steps
    output: list[int] = []
    arrays = {
        0: [],
        1: [],
        2: [ord(char) for char in frac.source_text],
    }

    while True:
        op = false_ops[ip]
        arg = false_args[ip]
        if op == 0:
            return output
        if op == 1:
            stack.append(arg)
            ip += 1
            continue
        if op == 2:
            stack.append(locals_[arg])
            ip += 1
            continue
        if op == 3:
            locals_[arg] = stack.pop()
            ip += 1
            continue
        if op == 4:
            b = stack.pop()
            a = stack.pop()
            stack.append(a + b)
            ip += 1
            continue
        if op == 5:
            b = stack.pop()
            a = stack.pop()
            stack.append(a - b)
            ip += 1
            continue
        if op == 6:
            b = stack.pop()
            a = stack.pop()
            stack.append(a * b)
            ip += 1
            continue
        if op == 7:
            b = stack.pop()
            a = stack.pop()
            stack.append(a // b)
            ip += 1
            continue
        if op == 8:
            b = stack.pop()
            a = stack.pop()
            stack.append(a % b)
            ip += 1
            continue
        if op == 9:
            b = stack.pop()
            a = stack.pop()
            stack.append(1 if a == b else 0)
            ip += 1
            continue
        if op == 10:
            b = stack.pop()
            a = stack.pop()
            stack.append(1 if a < b else 0)
            ip += 1
            continue
        if op == 11:
            ip = arg
            continue
        if op == 12:
            cond = stack.pop()
            ip = arg if cond == 0 else ip + 1
            continue
        if op == 13:
            stack.append(len(arrays[arg]))
            ip += 1
            continue
        if op == 14:
            idx = stack.pop()
            stack.append(arrays[arg][idx])
            ip += 1
            continue
        if op == 15:
            output.append(stack.pop())
            ip += 1
            continue
        if op == 16:
            stack.append(stack[-1])
            ip += 1
            continue
        if op == 17:
            stack.pop()
            ip += 1
            continue
        if op == 18:
            a = stack.pop()
            b = stack.pop()
            stack.append(a)
            stack.append(b)
            ip += 1
            continue
        if op == 19:
            b = stack.pop()
            a = stack.pop()
            stack.append(1 if a > b else 0)
            ip += 1
            continue
        if op == 20:
            b = stack.pop()
            a = stack.pop()
            stack.append(1 if a != 0 and b != 0 else 0)
            ip += 1
            continue
        if op == 21:
            arrays[arg].append(stack.pop())
            ip += 1
            continue
        raise RuntimeError(f"Unknown MiniFALSE opcode {op}")


def run_fractran_direct(frac: FractranProgram, n: int) -> list[int]:
    current = n
    while True:
        progressed = False
        for num, den in zip(frac.numerators, frac.denominators):
            if current % den == 0:
                current = (current // den) * num
                progressed = True
                break
        if not progressed:
            return [current]


def run_fractran_trace(frac: FractranProgram, n: int, step_limit: int = 10_000) -> list[int]:
    current = n
    trace = [current]
    steps = 0
    while steps < step_limit:
        progressed = False
        for num, den in zip(frac.numerators, frac.denominators):
            if current % den == 0:
                current = (current // den) * num
                trace.append(current)
                progressed = True
                steps += 1
                break
        if not progressed:
            return trace
    return trace


def parse_fractran(path: Path) -> FractranProgram:
    source_text = path.read_text(encoding="utf-8")
    numerators: list[int] = []
    denominators: list[int] = []
    for raw in source_text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        num_s, den_s = line.split("/", 1)
        numerators.append(int(num_s))
        denominators.append(int(den_s))
    return FractranProgram(path.stem, source_text, numerators, denominators)


def load_fractran(name: str) -> FractranProgram:
    path = PROGRAMS / f"{name}.frac"
    if not path.exists():
        available = ", ".join(sorted(p.stem for p in PROGRAMS.glob("*.frac")))
        raise FileNotFoundError(f"Unknown FRACTRAN program {name!r}; available: {available}")
    return parse_fractran(path)


def encode_multiply_input(a: int, b: int) -> int:
    if a < 0 or b < 0:
        raise ValueError("FRACTRAN multiplication encoding requires non-negative inputs")
    return (2**a) * (3**b)


def decode_exact_power(value: int, base: int) -> int | None:
    if value < 1 or base <= 1:
        return None
    exp = 0
    cur = value
    while cur % base == 0:
        cur //= base
        exp += 1
    return exp if cur == 1 else None


def false_source_codes(path: Path) -> list[int]:
    source = path.read_text(encoding="utf-8")
    return [ord(char) for char in source]


def frac_source_codes(frac: FractranProgram) -> list[int]:
    return [ord(char) for char in frac.source_text]


@lru_cache(maxsize=None)
def seed_false_runtime_cache(path: Path) -> tuple[list[int], list[int], list[int], list[int]]:
    source = path.read_text(encoding="utf-8")
    n = len(source)
    tok_kind = [0] * n
    tok_arg = [0] * n
    tok_next = [0] * n
    block_end = [0] * n

    bracket_stack: list[int] = []
    comment_depth = 0
    index = 0
    while index < n:
        char = source[index]
        if char == "{":
            comment_depth += 1
        elif char == "}" and comment_depth > 0:
            comment_depth -= 1
        elif comment_depth == 0:
            if char == "[":
                bracket_stack.append(index)
            elif char == "]":
                start = bracket_stack.pop()
                block_end[start] = index
        index += 1

    index = 0
    while index < n:
        char = source[index]
        if char.isspace():
            index += 1
            continue
        if char == "{":
            depth = 1
            index += 1
            while index < n and depth > 0:
                if source[index] == "{":
                    depth += 1
                elif source[index] == "}":
                    depth -= 1
                index += 1
            continue
        if char.isdigit() or (char == "-" and index + 1 < n and source[index + 1].isdigit()):
            end = index + 1
            while end < n and source[end].isdigit():
                end += 1
            tok_kind[index] = 1
            tok_arg[index] = int(source[index:end])
            tok_next[index] = end
            index = end
            continue
        if char == "[":
            tok_kind[index] = 2
            tok_arg[index] = block_end[index]
            tok_next[index] = block_end[index] + 1
            index += 1
            continue
        if char == "]":
            index += 1
            continue
        if "a" <= char <= "z":
            if index + 1 < n and source[index + 1] == ":":
                tok_kind[index] = 3
                tok_arg[index] = ord(char) - 97
                tok_next[index] = index + 2
                index += 2
                continue
            if index + 1 < n and source[index + 1] == ";":
                if index + 2 < n and source[index + 2] == "!" and char in FALSE_INTRINSIC_KIND:
                    tok_kind[index] = FALSE_INTRINSIC_KIND[char]
                    tok_next[index] = index + 3
                    index += 3
                    continue
                tok_kind[index] = 4
                tok_arg[index] = ord(char) - 97
                tok_next[index] = index + 2
                index += 2
                continue
        if char in FALSE_TOKEN_KIND:
            tok_kind[index] = FALSE_TOKEN_KIND[char]
            tok_next[index] = index + 1
            index += 1
            continue
        raise ValueError(f"Unsupported FALSE source character in cache seeding: {char!r}")

    return tok_kind, tok_arg, tok_next, block_end


@lru_cache(maxsize=1)
def validated_wsasm_source() -> str:
    wsasm_source = WS_VM_ASM.read_text(encoding="utf-8")
    ws_source = WS_VM.read_text(encoding="utf-8")
    generated = compile_wsasm_to_ws(wsasm_source)
    if generated != ws_source:
        raise RuntimeError("false_vm.ws does not match false_vm.wsasm; refusing fast Whitespace host path")
    return wsasm_source


def run_rfractran_trace(frac: FractranProgram, n: int, tries: int = 10000) -> list[int]:
    nums = ",".join(str(x) for x in frac.numerators)
    dens = ",".join(str(x) for x in frac.denominators)
    script = (
        "library(Rfractran);"
        f"trace <- fracDo(input={n}, nums=c({nums}), denoms=c({dens}), tries={tries}, liveUpdate=FALSE);"
        "cat(as.character(trace), sep='\\n')"
    )
    try:
        result = subprocess.run(
            ["Rscript", "-e", script],
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError as exc:
        raise RuntimeError("Rscript is not installed; cannot run Rfractran oracle") from exc
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.strip()
        raise RuntimeError(f"Rfractran execution failed: {stderr}") from exc

    lines = [
        line.strip()
        for line in result.stdout.splitlines()
        if line.strip() and not line.startswith("Loading required package:")
        and not line.startswith("Attaching package:")
        and "masked from" not in line
        and not line.startswith("The following objects are")
    ]
    return [int(line) for line in lines]


def run_chain(frac: FractranProgram, n: int) -> list[int]:
    ws_source = validated_wsasm_source()
    false_codes = false_source_codes(FALSE_VM)
    tok_kind, tok_arg, tok_next, block_end = seed_false_runtime_cache(FALSE_VM)
    env = {
        "globals": {"ip": 0, "op": 0, "arg": 0, "a": 0, "b": 0},
        "arrays": {
            "false_src": false_codes,
            "f_locals": [0] * FALSE_LOCAL_COUNT,
            "f_stack": [],
            "call_ret": [],
            "call_end": [],
            "call_mode": [],
            "call_cond": [],
            "call_body": [],
            "frac_nums": [],
            "frac_dens": [],
            "frac_src": frac_source_codes(frac),
            "block_end": list(block_end),
            "tok_kind": list(tok_kind),
            "tok_arg": list(tok_arg),
            "tok_next": list(tok_next),
        },
    }
    env["arrays"]["f_locals"][FALSE_VAR_INDEX["x"]] = n
    return run_ws(ws_source, env)


def run_chain_trace(frac: FractranProgram, n: int, steps: int) -> list[int]:
    ws_source = validated_wsasm_source()
    false_codes = false_source_codes(FALSE_TRACE_VM)
    tok_kind, tok_arg, tok_next, block_end = seed_false_runtime_cache(FALSE_TRACE_VM)
    env = {
        "globals": {"ip": 0, "op": 0, "arg": 0, "a": 0, "b": 0},
        "arrays": {
            "false_src": false_codes,
            "f_locals": [0] * FALSE_LOCAL_COUNT,
            "f_stack": [],
            "call_ret": [],
            "call_end": [],
            "call_mode": [],
            "call_cond": [],
            "call_body": [],
            "frac_nums": [],
            "frac_dens": [],
            "frac_src": frac_source_codes(frac),
            "block_end": list(block_end),
            "tok_kind": list(tok_kind),
            "tok_arg": list(tok_arg),
            "tok_next": list(tok_next),
        },
    }
    env["arrays"]["f_locals"][FALSE_VAR_INDEX["x"]] = n
    env["arrays"]["f_locals"][FALSE_VAR_INDEX["s"]] = steps
    return run_ws(ws_source, env)


def verify_program(name: str, n: int) -> tuple[list[int], list[int], list[int]]:
    frac = load_fractran(name)
    direct_frac = run_fractran_direct(frac, n)
    false_ops, false_args = compile_false_file(FALSE_VM)
    direct_false = run_false_direct(false_ops, false_args, n, frac)
    chained = run_chain(frac, n)
    if direct_frac != direct_false or direct_false != chained:
        raise AssertionError(
            f"Mismatch for {name}({n}): fractran={direct_frac}, false={direct_false}, chain={chained}"
        )
    return direct_frac, direct_false, chained


def verify_against_rfractran(name: str, n: int, tries: int = 10000) -> dict[str, list[int]]:
    frac = load_fractran(name)
    python_trace = run_fractran_trace(frac, n, step_limit=tries)
    r_trace = run_rfractran_trace(frac, n, tries=tries)
    false_ops, false_args = compile_false_file(FALSE_VM)
    false_final = run_false_direct(false_ops, false_args, n, frac)
    chained_final = run_chain(frac, n)

    if python_trace != r_trace:
        raise AssertionError(
            f"Python FRACTRAN trace != Rfractran trace for {name}({n}): "
            f"{python_trace} vs {r_trace}"
        )
    if false_final != python_trace[-1:]:
        raise AssertionError(
            f"MiniFALSE final != FRACTRAN final for {name}({n}): "
            f"{false_final} vs {python_trace[-1:]}"
        )
    if chained_final != python_trace[-1:]:
        raise AssertionError(
            f"Chain final != FRACTRAN final for {name}({n}): "
            f"{chained_final} vs {python_trace[-1:]}"
        )

    return {
        "python_trace": python_trace,
        "r_trace": r_trace,
        "false_final": false_final,
        "chained_final": chained_final,
    }


def verify_trace_against_rfractran(name: str, n: int, steps: int) -> dict[str, list[int]]:
    frac = load_fractran(name)
    python_trace = run_fractran_trace(frac, n, step_limit=steps)
    r_trace = run_rfractran_trace(frac, n, tries=steps)
    false_ops, false_args = compile_false_file(FALSE_TRACE_VM)
    false_trace = run_false_trace_direct(false_ops, false_args, n, frac, steps)
    chained_trace = run_chain_trace(frac, n, steps)

    if python_trace != r_trace:
        raise AssertionError(
            f"Python FRACTRAN trace != Rfractran trace for {name}({n})"
        )
    if false_trace != python_trace:
        raise AssertionError(
            f"MiniFALSE trace != FRACTRAN trace for {name}({n})"
        )
    if chained_trace != python_trace:
        raise AssertionError(
            f"Chain trace != FRACTRAN trace for {name}({n})"
        )

    return {
        "python_trace": python_trace,
        "r_trace": r_trace,
        "false_trace": false_trace,
        "chained_trace": chained_trace,
    }


def powers_of_two_exponents(trace: list[int], *, skip_first: bool = True) -> list[int]:
    exponents: list[int] = []
    terms = trace[1:] if skip_first else trace
    for value in terms:
        power = decode_exact_power(value, 2)
        if power is not None:
            exponents.append(power)
    return exponents


def prime_generator_trace_until(count: int, *, step_chunk: int = 2000) -> dict[str, Any]:
    frac = load_fractran("prime_generator")
    step_budget = step_chunk
    while True:
        trace = run_chain_trace(frac, 2, step_budget)
        exponents = powers_of_two_exponents(trace, skip_first=True)
        if len(exponents) >= count:
            return {
                "trace": trace,
                "exponents": exponents[:count],
                "steps": len(trace) - 1,
                "step_budget": step_budget,
            }
        step_budget *= 2


def list_programs() -> list[str]:
    return sorted(p.stem for p in PROGRAMS.glob("*.frac"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    run_parser = sub.add_parser("run", help="Run a FRACTRAN program through the full chain")
    run_parser.add_argument("program", choices=list_programs())
    run_parser.add_argument("n", type=int)

    direct_parser = sub.add_parser("direct", help="Run FRACTRAN directly in Python")
    direct_parser.add_argument("program", choices=list_programs())
    direct_parser.add_argument("n", type=int)

    verify_parser = sub.add_parser("verify", help="Verify direct, MiniFALSE, and full-chain semantics")
    verify_parser.add_argument("program", nargs="?", choices=list_programs())
    verify_parser.add_argument("n", nargs="?", type=int)

    oracle_parser = sub.add_parser(
        "oracle-verify",
        help="Verify against the external Rfractran interpreter as well as the chain",
    )
    oracle_parser.add_argument("program", nargs="?")
    oracle_parser.add_argument("n", nargs="?", type=int)

    mult_parser = sub.add_parser(
        "multiply",
        help="Run the FRACTRAN multiplication program on encoded inputs a,b",
    )
    mult_parser.add_argument("a", type=int)
    mult_parser.add_argument("b", type=int)

    mult_oracle_parser = sub.add_parser(
        "multiply-oracle",
        help="Cross-check the FRACTRAN multiplication program against Rfractran",
    )
    mult_oracle_parser.add_argument("a", type=int)
    mult_oracle_parser.add_argument("b", type=int)

    trace_parser = sub.add_parser(
        "trace-oracle",
        help="Compare full FRACTRAN traces against Rfractran and the chain",
    )
    trace_parser.add_argument("program", choices=list_programs())
    trace_parser.add_argument("n", type=int)
    trace_parser.add_argument("steps", type=int)

    prime_parser = sub.add_parser(
        "prime-demo",
        help="Run Conway's prime-generating FRACTRAN program through the chain",
    )
    prime_parser.add_argument("count", type=int)

    args = parser.parse_args(argv)

    if args.command == "run":
        print(" ".join(str(x) for x in run_chain(load_fractran(args.program), args.n)))
        return 0

    if args.command == "direct":
        print(" ".join(str(x) for x in run_fractran_direct(load_fractran(args.program), args.n)))
        return 0

    if args.command == "verify":
        if args.program:
            n = args.n if args.n is not None else 1
            result, _, _ = verify_program(args.program, n)
            print(f"verified {args.program}({n}) -> {' '.join(str(x) for x in result)}")
            return 0
        samples = {
            "strip_twos": 40,
            "halve_then_triple": 14,
            "quarter_then_five": 28,
        }
        for name, n in samples.items():
            result, _, _ = verify_program(name, n)
            print(f"verified {name}({n}) -> {' '.join(str(x) for x in result)}")
        return 0

    if args.command == "oracle-verify":
        if args.program:
            n = args.n if args.n is not None else 1
            info = verify_against_rfractran(args.program, n)
            print(
                f"oracle-verified {args.program}({n}) -> "
                f"final {info['chained_final'][0]} after {len(info['python_trace']) - 1} steps"
            )
            return 0
        samples = {
            "strip_twos": 40,
            "halve_then_triple": 14,
            "quarter_then_five": 28,
            "multiply": encode_multiply_input(3, 2),
        }
        for name, n in samples.items():
            info = verify_against_rfractran(name, n)
            print(
                f"oracle-verified {name}({n}) -> "
                f"final {info['chained_final'][0]} after {len(info['python_trace']) - 1} steps"
            )
        return 0

    if args.command == "multiply":
        encoded = encode_multiply_input(args.a, args.b)
        result = run_chain(load_fractran("multiply"), encoded)[0]
        power = decode_exact_power(result, 5)
        if power is None:
            print(result)
        else:
            print(f"{result}  # 5^{power}")
        return 0

    if args.command == "multiply-oracle":
        encoded = encode_multiply_input(args.a, args.b)
        info = verify_against_rfractran("multiply", encoded)
        result = info["chained_final"][0]
        power = decode_exact_power(result, 5)
        expected = args.a * args.b
        if power != expected:
            raise AssertionError(
                f"multiply({args.a}, {args.b}) expected 5^{expected}, got {result}"
            )
        print(
            f"oracle-verified multiply({args.a}, {args.b}) -> {result} = 5^{power} "
            f"after {len(info['python_trace']) - 1} steps"
        )
        return 0

    if args.command == "trace-oracle":
        info = verify_trace_against_rfractran(args.program, args.n, args.steps)
        print(
            f"trace-oracle-verified {args.program}({args.n}) with "
            f"{len(info['chained_trace'])} trace terms"
        )
        return 0

    if args.command == "prime-demo":
        info = prime_generator_trace_until(args.count)
        print(" ".join(str(x) for x in info["exponents"]))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
