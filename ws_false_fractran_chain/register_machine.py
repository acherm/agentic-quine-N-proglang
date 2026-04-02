#!/usr/bin/env python3
"""Compile a small register machine into FRACTRAN and verify via the chain.

Instruction set:
  inc <reg> <target>
  decjz <reg> <nonzero_target> <zero_target>
  halt

Registers hold non-negative integers.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from chain import (
    FractranProgram,
    run_chain,
    run_fractran_direct,
    run_rfractran_trace,
)


ROOT = Path(__file__).resolve().parent
MACHINES = ROOT / "machines"


@dataclass
class Inc:
    reg: int
    target: str


@dataclass
class DecJz:
    reg: int
    nonzero: str
    zero: str


@dataclass
class Halt:
    pass


Instruction = Inc | DecJz | Halt


@dataclass
class Machine:
    name: str
    labels: list[str]
    code: dict[str, Instruction]
    register_count: int
    start_label: str


@dataclass
class CompiledProgram:
    fractran: FractranProgram
    reg_primes: list[int]
    state_primes: dict[str, int]
    temp_primes: dict[str, int]
    start_state_prime: int
    halt_state_prime: int | None


def first_primes(n: int) -> list[int]:
    primes: list[int] = []
    candidate = 2
    while len(primes) < n:
        is_prime = True
        for p in primes:
            if p * p > candidate:
                break
            if candidate % p == 0:
                is_prime = False
                break
        if is_prime:
            primes.append(candidate)
        candidate += 1
    return primes


def format_fractran_source(numerators: list[int], denominators: list[int]) -> str:
    return "".join(f"{n}/{d}\n" for n, d in zip(numerators, denominators))


def parse_machine(path: Path) -> Machine:
    labels: list[str] = []
    code: dict[str, Instruction] = {}
    current_label: str | None = None
    max_reg = -1

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.endswith(":"):
            current_label = line[:-1].strip()
            labels.append(current_label)
            continue
        if current_label is None:
            raise ValueError(f"Instruction without label in {path}")
        parts = line.split()
        op = parts[0].lower()
        if op == "inc":
            reg = int(parts[1])
            max_reg = max(max_reg, reg)
            code[current_label] = Inc(reg=reg, target=parts[2])
        elif op == "decjz":
            reg = int(parts[1])
            max_reg = max(max_reg, reg)
            code[current_label] = DecJz(reg=reg, nonzero=parts[2], zero=parts[3])
        elif op == "halt":
            code[current_label] = Halt()
        else:
            raise ValueError(f"Unknown machine opcode {op!r} in {path}")
        current_label = None

    if not labels:
        raise ValueError(f"Empty machine: {path}")

    return Machine(
        name=path.stem,
        labels=labels,
        code=code,
        register_count=max_reg + 1 if max_reg >= 0 else 0,
        start_label=labels[0],
    )


def compile_machine(machine: Machine) -> CompiledProgram:
    state_labels = machine.labels
    dec_labels = [label for label in machine.labels if isinstance(machine.code[label], DecJz)]

    total_primes = machine.register_count + len(state_labels) + len(dec_labels)
    primes = first_primes(total_primes + 5)

    reg_primes = primes[: machine.register_count]
    offset = machine.register_count
    state_primes = {
        label: primes[offset + i] for i, label in enumerate(state_labels)
    }
    temp_primes = {
        label: primes[offset + len(state_labels) + i] for i, label in enumerate(dec_labels)
    }

    numerators: list[int] = []
    denominators: list[int] = []

    for label in state_labels:
        instr = machine.code[label]
        state_prime = state_primes[label]
        if isinstance(instr, Inc):
            numerators.append(state_primes[instr.target] * reg_primes[instr.reg])
            denominators.append(state_prime)
        elif isinstance(instr, DecJz):
            tmp = temp_primes[label]
            reg_prime = reg_primes[instr.reg]
            numerators.extend([
                tmp,
                state_primes[instr.nonzero],
                state_primes[instr.zero],
            ])
            denominators.extend([
                state_prime * reg_prime,
                tmp,
                state_prime,
            ])
        elif isinstance(instr, Halt):
            continue
        else:
            raise TypeError(f"Unsupported instruction {instr!r}")

    halt_state = None
    halt_labels = [label for label in state_labels if isinstance(machine.code[label], Halt)]
    if halt_labels:
        halt_state = state_primes[halt_labels[0]]

    return CompiledProgram(
        fractran=FractranProgram(
            machine.name,
            format_fractran_source(numerators, denominators),
            numerators,
            denominators,
        ),
        reg_primes=reg_primes,
        state_primes=state_primes,
        temp_primes=temp_primes,
        start_state_prime=state_primes[machine.start_label],
        halt_state_prime=halt_state,
    )


def encode_registers(compiled: CompiledProgram, registers: list[int]) -> int:
    value = compiled.start_state_prime
    for prime, count in zip(compiled.reg_primes, registers):
        value *= prime**count
    return value


def factor_exponent(value: int, prime: int) -> int:
    exp = 0
    cur = value
    while cur % prime == 0:
        cur //= prime
        exp += 1
    return exp


def decode_registers(compiled: CompiledProgram, value: int) -> list[int]:
    return [factor_exponent(value, p) for p in compiled.reg_primes]


def run_machine_direct(machine: Machine, registers: list[int], step_limit: int = 100_000) -> list[int]:
    regs = list(registers)
    pc = machine.start_label
    steps = 0
    while steps < step_limit:
        instr = machine.code[pc]
        if isinstance(instr, Inc):
            regs[instr.reg] += 1
            pc = instr.target
        elif isinstance(instr, DecJz):
            if regs[instr.reg] > 0:
                regs[instr.reg] -= 1
                pc = instr.nonzero
            else:
                pc = instr.zero
        elif isinstance(instr, Halt):
            return regs
        else:
            raise TypeError(f"Unsupported instruction {instr!r}")
        steps += 1
    raise RuntimeError(f"Machine exceeded step limit {step_limit}")


def verify_machine(name: str, registers: list[int]) -> dict[str, Any]:
    machine = parse_machine(MACHINES / f"{name}.mrm")
    compiled = compile_machine(machine)
    encoded = encode_registers(compiled, registers)

    direct_regs = run_machine_direct(machine, registers)
    fractran_final = run_fractran_direct(compiled.fractran, encoded)[0]
    chain_final = run_chain(compiled.fractran, encoded)[0]
    r_trace = run_rfractran_trace(compiled.fractran, encoded, tries=10000)
    r_final = r_trace[-1]

    fractran_regs = decode_registers(compiled, fractran_final)
    chain_regs = decode_registers(compiled, chain_final)
    r_regs = decode_registers(compiled, r_final)

    if direct_regs != fractran_regs or direct_regs != chain_regs or direct_regs != r_regs:
        raise AssertionError(
            f"Mismatch for {name}{tuple(registers)}: "
            f"machine={direct_regs}, fractran={fractran_regs}, "
            f"chain={chain_regs}, rfractran={r_regs}"
        )

    return {
        "machine": machine,
        "compiled": compiled,
        "direct_regs": direct_regs,
        "fractran_final": fractran_final,
        "chain_final": chain_final,
        "r_final": r_final,
    }


def list_machines() -> list[str]:
    return sorted(path.stem for path in MACHINES.glob("*.mrm"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    verify_parser = sub.add_parser("verify", help="Verify a machine via FRACTRAN, Rfractran, and the chain")
    verify_parser.add_argument("machine", choices=list_machines())
    verify_parser.add_argument("registers", nargs="*", type=int)

    emit_parser = sub.add_parser("emit", help="Print the compiled FRACTRAN fractions")
    emit_parser.add_argument("machine", choices=list_machines())

    args = parser.parse_args(argv)

    if args.command == "verify":
        info = verify_machine(args.machine, args.registers)
        print(
            f"verified {args.machine}{tuple(args.registers)} -> "
            f"registers {info['direct_regs']}"
        )
        return 0

    if args.command == "emit":
        machine = parse_machine(MACHINES / f"{args.machine}.mrm")
        compiled = compile_machine(machine)
        print(",".join(
            f"{n}/{d}" for n, d in zip(compiled.fractran.numerators, compiled.fractran.denominators)
        ))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
