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

The current implementation still lowers raw FALSE source into an internal
execution form for the Whitespace-hosted VM, but the fixed artifacts consumed
at runtime are now concrete Whitespace and FALSE source files.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import subprocess
from typing import Any

from source_langs import (
    FALSE_LOCAL_COUNT,
    FALSE_OPCODES,
    FALSE_VAR_INDEX,
    compile_false_file,
    run_raw_whitespace,
)


ROOT = Path(__file__).resolve().parent
PROGRAMS = ROOT / "programs"
WS_VM = ROOT / "false_vm.ws"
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

@dataclass
class FractranProgram:
    name: str
    numerators: list[int]
    denominators: list[int]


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


def run_ws(program_source: str, env: dict[str, Any]) -> list[int]:
    instructions, labels = parse_wsasm(program_source)
    stack: list[int] = []
    globals_: dict[str, int] = dict(env.get("globals", {}))
    arrays: dict[str, list[int]] = env["arrays"]
    output: list[int] = []
    ip = 0

    def jump_to(label: str) -> None:
        nonlocal ip
        if label not in labels:
            raise ValueError(f"Unknown MiniWhitespace label: {label}")
        ip = labels[label]

    while ip < len(instructions):
        op, arg_token = instructions[ip]
        arg = ws_value(arg_token, globals_)

        if op == "push":
            stack.append(int(arg))
            ip += 1
            continue
        if op == "gload":
            name = str(arg_token)
            stack.append(int(globals_.get(name, 0)))
            ip += 1
            continue
        if op == "gstore":
            name = str(arg_token)
            globals_[name] = int(stack.pop())
            ip += 1
            continue
        if op == "dup":
            stack.append(stack[-1])
            ip += 1
            continue
        if op == "swap":
            a = stack.pop()
            b = stack.pop()
            stack.append(a)
            stack.append(b)
            ip += 1
            continue
        if op == "pop":
            stack.pop()
            ip += 1
            continue
        if op == "add":
            b = stack.pop()
            a = stack.pop()
            stack.append(a + b)
            ip += 1
            continue
        if op == "sub":
            b = stack.pop()
            a = stack.pop()
            stack.append(a - b)
            ip += 1
            continue
        if op == "mul":
            b = stack.pop()
            a = stack.pop()
            stack.append(a * b)
            ip += 1
            continue
        if op == "div":
            b = stack.pop()
            a = stack.pop()
            stack.append(a // b)
            ip += 1
            continue
        if op == "mod":
            b = stack.pop()
            a = stack.pop()
            stack.append(a % b)
            ip += 1
            continue
        if op == "eq":
            b = stack.pop()
            a = stack.pop()
            stack.append(1 if a == b else 0)
            ip += 1
            continue
        if op == "lt":
            b = stack.pop()
            a = stack.pop()
            stack.append(1 if a < b else 0)
            ip += 1
            continue
        if op == "gt":
            b = stack.pop()
            a = stack.pop()
            stack.append(1 if a > b else 0)
            ip += 1
            continue
        if op == "readarr":
            idx = int(stack.pop())
            stack.append(int(arrays[str(arg_token)][idx]))
            ip += 1
            continue
        if op == "writearr":
            value = int(stack.pop())
            idx = int(stack.pop())
            arrays[str(arg_token)][idx] = value
            ip += 1
            continue
        if op == "arrpush":
            value = int(stack.pop())
            arrays[str(arg_token)].append(value)
            ip += 1
            continue
        if op == "arrpop":
            arr = arrays[str(arg_token)]
            if not arr:
                raise RuntimeError(f"MiniWhitespace arrpop on empty array {arg_token}")
            stack.append(int(arr.pop()))
            ip += 1
            continue
        if op == "lenarr":
            stack.append(len(arrays[str(arg_token)]))
            ip += 1
            continue
        if op == "emit":
            output.append(int(stack.pop()))
            ip += 1
            continue
        if op == "jump":
            jump_to(str(arg_token))
            continue
        if op == "jz":
            cond = int(stack.pop())
            if cond == 0:
                jump_to(str(arg_token))
            else:
                ip += 1
            continue
        if op == "jnz":
            cond = int(stack.pop())
            if cond != 0:
                jump_to(str(arg_token))
            else:
                ip += 1
            continue
        if op == "halt":
            return output

        raise RuntimeError(f"Unhandled MiniWhitespace opcode: {op}")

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
        0: frac.numerators,
        1: frac.denominators,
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
        raise RuntimeError(f"Unknown MiniFALSE opcode {op}")


def run_false_trace_direct(false_ops: list[int], false_args: list[int], n: int, frac: FractranProgram, steps: int) -> list[int]:
    ip = 0
    stack: list[int] = []
    locals_ = [0] * FALSE_LOCAL_COUNT
    locals_[FALSE_VAR_INDEX["x"]] = n
    locals_[FALSE_VAR_INDEX["s"]] = steps
    output: list[int] = []
    arrays = {
        0: frac.numerators,
        1: frac.denominators,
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
    numerators: list[int] = []
    denominators: list[int] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        num_s, den_s = line.split("/", 1)
        numerators.append(int(num_s))
        denominators.append(int(den_s))
    return FractranProgram(path.stem, numerators, denominators)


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
    ws_source = WS_VM.read_text(encoding="utf-8")
    env = {
        "globals": {"ip": 0, "op": 0, "arg": 0, "a": 0, "b": 0},
        "arrays": {
            "false_src": false_source_codes(FALSE_VM),
            "f_locals": [0] * FALSE_LOCAL_COUNT,
            "f_stack": [],
            "call_ret": [],
            "call_end": [],
            "call_mode": [],
            "call_cond": [],
            "call_body": [],
            "frac_nums": list(frac.numerators),
            "frac_dens": list(frac.denominators),
        },
    }
    env["arrays"]["f_locals"][FALSE_VAR_INDEX["x"]] = n
    return run_raw_whitespace(ws_source, env)


def run_chain_trace(frac: FractranProgram, n: int, steps: int) -> list[int]:
    ws_source = WS_VM.read_text(encoding="utf-8")
    env = {
        "globals": {"ip": 0, "op": 0, "arg": 0, "a": 0, "b": 0},
        "arrays": {
            "false_src": false_source_codes(FALSE_TRACE_VM),
            "f_locals": [0] * FALSE_LOCAL_COUNT,
            "f_stack": [],
            "call_ret": [],
            "call_end": [],
            "call_mode": [],
            "call_cond": [],
            "call_body": [],
            "frac_nums": list(frac.numerators),
            "frac_dens": list(frac.denominators),
        },
    }
    env["arrays"]["f_locals"][FALSE_VAR_INDEX["x"]] = n
    env["arrays"]["f_locals"][FALSE_VAR_INDEX["s"]] = steps
    return run_raw_whitespace(ws_source, env)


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
