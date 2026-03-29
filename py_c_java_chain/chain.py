#!/usr/bin/env python3
"""Prototype: Python -> MiniC -> MiniJava chain.

The chain is intentionally executable and bounded:

  Python host
    interprets
  a fixed MiniC program
    that interprets
  a MiniJava-like stack bytecode program

This is not full C or full Java semantics. It is a practical, runnable
instantiation of the N-language interpreter-chain model using disciplined,
language-shaped subsets.
"""

from __future__ import annotations

import argparse
import dataclasses
from pathlib import Path
import re
import sys
from typing import Any


ROOT = Path(__file__).resolve().parent
PROGRAMS = ROOT / "programs"
MINIC_VM = ROOT / "minijava_vm.mc"


TOKEN_RE = re.compile(
    r"""
    \s*
    (
        //.*?$ |
        [A-Za-z_][A-Za-z0-9_]* |
        \d+ |
        == | != | <= | >= | && | \|\| |
        [{}();,+\-*/%<>!=]
    )
    """,
    re.MULTILINE | re.VERBOSE,
)


def tokenize(source: str) -> list[str]:
    tokens: list[str] = []
    pos = 0
    while pos < len(source):
        if source[pos:].strip() == "":
            break
        match = TOKEN_RE.match(source, pos)
        if not match:
            chunk = source[pos : pos + 40]
            raise SyntaxError(f"Unexpected MiniC input near: {chunk!r}")
        token = match.group(1)
        pos = match.end()
        if token.startswith("//"):
            continue
        tokens.append(token)
    return tokens


@dataclasses.dataclass
class IntLiteral:
    value: int


@dataclasses.dataclass
class Var:
    name: str


@dataclasses.dataclass
class Unary:
    op: str
    expr: Any


@dataclasses.dataclass
class Binary:
    op: str
    left: Any
    right: Any


@dataclasses.dataclass
class Call:
    name: str
    args: list[Any]


@dataclasses.dataclass
class Let:
    name: str
    expr: Any


@dataclasses.dataclass
class Assign:
    name: str
    expr: Any


@dataclasses.dataclass
class ExprStmt:
    expr: Any


@dataclasses.dataclass
class While:
    cond: Any
    body: list[Any]


@dataclasses.dataclass
class If:
    cond: Any
    then_body: list[Any]
    else_body: list[Any]


@dataclasses.dataclass
class Print:
    expr: Any


class MiniCParser:
    def __init__(self, source: str):
        self.tokens = tokenize(source)
        self.pos = 0

    def peek(self) -> str | None:
        if self.pos >= len(self.tokens):
            return None
        return self.tokens[self.pos]

    def consume(self, expected: str | None = None) -> str:
        token = self.peek()
        if token is None:
            raise SyntaxError("Unexpected end of MiniC input")
        if expected is not None and token != expected:
            raise SyntaxError(f"Expected {expected!r}, got {token!r}")
        self.pos += 1
        return token

    def parse(self) -> list[Any]:
        statements = []
        while self.peek() is not None:
            statements.append(self.parse_stmt())
        return statements

    def parse_block(self) -> list[Any]:
        self.consume("{")
        body = []
        while self.peek() != "}":
            body.append(self.parse_stmt())
        self.consume("}")
        return body

    def parse_stmt(self) -> Any:
        token = self.peek()
        if token == "let":
            self.consume("let")
            name = self.consume()
            self.consume("=")
            expr = self.parse_expr()
            self.consume(";")
            return Let(name, expr)
        if token == "while":
            self.consume("while")
            self.consume("(")
            cond = self.parse_expr()
            self.consume(")")
            return While(cond, self.parse_block())
        if token == "if":
            self.consume("if")
            self.consume("(")
            cond = self.parse_expr()
            self.consume(")")
            then_body = self.parse_block()
            else_body: list[Any] = []
            if self.peek() == "else":
                self.consume("else")
                else_body = self.parse_block()
            return If(cond, then_body, else_body)
        if token == "print":
            self.consume("print")
            self.consume("(")
            expr = self.parse_expr()
            self.consume(")")
            self.consume(";")
            return Print(expr)

        if (
            token is not None
            and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", token)
            and self.pos + 1 < len(self.tokens)
            and self.tokens[self.pos + 1] == "="
        ):
            name = self.consume()
            self.consume("=")
            expr = self.parse_expr()
            self.consume(";")
            return Assign(name, expr)

        expr = self.parse_expr()
        self.consume(";")
        return ExprStmt(expr)

    def parse_expr(self) -> Any:
        return self.parse_or()

    def parse_or(self) -> Any:
        expr = self.parse_and()
        while self.peek() == "||":
            op = self.consume()
            expr = Binary(op, expr, self.parse_and())
        return expr

    def parse_and(self) -> Any:
        expr = self.parse_equality()
        while self.peek() == "&&":
            op = self.consume()
            expr = Binary(op, expr, self.parse_equality())
        return expr

    def parse_equality(self) -> Any:
        expr = self.parse_relational()
        while self.peek() in {"==", "!="}:
            op = self.consume()
            expr = Binary(op, expr, self.parse_relational())
        return expr

    def parse_relational(self) -> Any:
        expr = self.parse_additive()
        while self.peek() in {"<", "<=", ">", ">="}:
            op = self.consume()
            expr = Binary(op, expr, self.parse_additive())
        return expr

    def parse_additive(self) -> Any:
        expr = self.parse_term()
        while self.peek() in {"+", "-"}:
            op = self.consume()
            expr = Binary(op, expr, self.parse_term())
        return expr

    def parse_term(self) -> Any:
        expr = self.parse_unary()
        while self.peek() in {"*", "/", "%"}:
            op = self.consume()
            expr = Binary(op, expr, self.parse_unary())
        return expr

    def parse_unary(self) -> Any:
        if self.peek() in {"!", "-"}:
            op = self.consume()
            return Unary(op, self.parse_unary())
        return self.parse_primary()

    def parse_primary(self) -> Any:
        token = self.peek()
        if token is None:
            raise SyntaxError("Unexpected end of expression")
        if token == "(":
            self.consume("(")
            expr = self.parse_expr()
            self.consume(")")
            return expr
        if token.isdigit():
            self.consume()
            return IntLiteral(int(token))
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", token):
            name = self.consume()
            if self.peek() == "(":
                self.consume("(")
                args = []
                if self.peek() != ")":
                    args.append(self.parse_expr())
                    while self.peek() == ",":
                        self.consume(",")
                        args.append(self.parse_expr())
                self.consume(")")
                return Call(name, args)
            return Var(name)
        raise SyntaxError(f"Unexpected token in expression: {token!r}")


class MiniCRuntime:
    def __init__(self, program: list[Any], env: dict[str, Any]):
        self.program = program
        self.env = env
        self.output: list[int] = []

    def truthy(self, value: Any) -> int:
        return 1 if value else 0

    def eval_expr(self, expr: Any) -> Any:
        if isinstance(expr, IntLiteral):
            return expr.value
        if isinstance(expr, Var):
            if expr.name not in self.env:
                raise NameError(f"Undefined MiniC variable: {expr.name}")
            return self.env[expr.name]
        if isinstance(expr, Unary):
            value = self.eval_expr(expr.expr)
            if expr.op == "!":
                return 0 if value else 1
            if expr.op == "-":
                return -int(value)
            raise ValueError(f"Unsupported unary operator: {expr.op}")
        if isinstance(expr, Binary):
            left = self.eval_expr(expr.left)
            right = self.eval_expr(expr.right)
            op = expr.op
            if op == "+":
                return int(left) + int(right)
            if op == "-":
                return int(left) - int(right)
            if op == "*":
                return int(left) * int(right)
            if op == "/":
                return int(left) // int(right)
            if op == "%":
                return int(left) % int(right)
            if op == "==":
                return self.truthy(left == right)
            if op == "!=":
                return self.truthy(left != right)
            if op == "<":
                return self.truthy(int(left) < int(right))
            if op == "<=":
                return self.truthy(int(left) <= int(right))
            if op == ">":
                return self.truthy(int(left) > int(right))
            if op == ">=":
                return self.truthy(int(left) >= int(right))
            if op == "&&":
                return self.truthy(bool(left) and bool(right))
            if op == "||":
                return self.truthy(bool(left) or bool(right))
            raise ValueError(f"Unsupported binary operator: {op}")
        if isinstance(expr, Call):
            return self.call_builtin(expr.name, [self.eval_expr(arg) for arg in expr.args])
        raise TypeError(f"Unsupported MiniC expression node: {type(expr)!r}")

    def call_builtin(self, name: str, args: list[Any]) -> Any:
        if name == "get":
            seq, idx = args
            return seq[int(idx)]
        if name == "set":
            seq, idx, value = args
            seq[int(idx)] = int(value)
            return int(value)
        if name == "len":
            (seq,) = args
            return len(seq)
        if name == "push":
            seq, value = args
            seq.append(int(value))
            return len(seq)
        if name == "pop":
            (seq,) = args
            if not seq:
                raise RuntimeError("MiniC pop() on empty stack")
            return seq.pop()
        if name == "peek":
            (seq,) = args
            if not seq:
                raise RuntimeError("MiniC peek() on empty stack")
            return seq[-1]
        if name == "read_int":
            pos = int(self.env["input_pos"])
            inputs = self.env["inputs"]
            if pos >= len(inputs):
                raise RuntimeError("MiniC read_int() past end of input")
            value = int(inputs[pos])
            self.env["input_pos"] = pos + 1
            return value
        raise NameError(f"Unknown MiniC builtin: {name}")

    def exec_block(self, statements: list[Any]) -> None:
        for stmt in statements:
            self.exec_stmt(stmt)

    def exec_stmt(self, stmt: Any) -> None:
        if isinstance(stmt, Let):
            if stmt.name in self.env:
                raise RuntimeError(f"MiniC variable already defined: {stmt.name}")
            self.env[stmt.name] = self.eval_expr(stmt.expr)
            return
        if isinstance(stmt, Assign):
            if stmt.name not in self.env:
                raise RuntimeError(f"MiniC assignment to undefined variable: {stmt.name}")
            self.env[stmt.name] = self.eval_expr(stmt.expr)
            return
        if isinstance(stmt, ExprStmt):
            self.eval_expr(stmt.expr)
            return
        if isinstance(stmt, Print):
            self.output.append(int(self.eval_expr(stmt.expr)))
            return
        if isinstance(stmt, While):
            while self.eval_expr(stmt.cond):
                self.exec_block(stmt.body)
            return
        if isinstance(stmt, If):
            if self.eval_expr(stmt.cond):
                self.exec_block(stmt.then_body)
            else:
                self.exec_block(stmt.else_body)
            return
        raise TypeError(f"Unsupported MiniC statement node: {type(stmt)!r}")

    def run(self) -> list[int]:
        self.exec_block(self.program)
        return self.output


OPCODES = {
    "halt": 0,
    "iconst": 1,
    "iload": 2,
    "istore": 3,
    "iadd": 4,
    "isub": 5,
    "imul": 6,
    "idiv": 7,
    "print": 8,
    "goto": 9,
    "if_icmpgt": 10,
    "if_icmple": 11,
    "read_int": 12,
}


@dataclasses.dataclass
class MiniJavaProgram:
    name: str
    ops: list[int]
    args: list[int]
    local_count: int


def assemble_minijava(path: Path) -> MiniJavaProgram:
    raw_lines = path.read_text(encoding="utf-8").splitlines()
    cleaned: list[str] = []
    labels: dict[str, int] = {}
    pc = 0
    for raw in raw_lines:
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
    max_local = -1
    for line in cleaned:
        parts = line.split()
        opname = parts[0].lower()
        if opname not in OPCODES:
            raise ValueError(f"Unknown MiniJava opcode {opname!r} in {path}")
        opcode = OPCODES[opname]
        arg = 0
        if len(parts) > 1:
            raw_arg = parts[1]
            if raw_arg in labels:
                arg = labels[raw_arg]
            else:
                arg = int(raw_arg)
        ops.append(opcode)
        args.append(arg)
        if opname in {"iload", "istore"}:
            max_local = max(max_local, arg)

    return MiniJavaProgram(
        name=path.stem,
        ops=ops,
        args=args,
        local_count=max(1, max_local + 1),
    )


def run_minijava_direct(program: MiniJavaProgram, inputs: list[int]) -> list[int]:
    ip = 0
    stack: list[int] = []
    locals_: list[int] = [0] * program.local_count
    outputs: list[int] = []
    input_pos = 0

    while True:
        opcode = program.ops[ip]
        arg = program.args[ip]

        if opcode == OPCODES["halt"]:
            return outputs
        if opcode == OPCODES["iconst"]:
            stack.append(arg)
            ip += 1
            continue
        if opcode == OPCODES["iload"]:
            stack.append(locals_[arg])
            ip += 1
            continue
        if opcode == OPCODES["istore"]:
            locals_[arg] = stack.pop()
            ip += 1
            continue
        if opcode == OPCODES["iadd"]:
            b = stack.pop()
            a = stack.pop()
            stack.append(a + b)
            ip += 1
            continue
        if opcode == OPCODES["isub"]:
            b = stack.pop()
            a = stack.pop()
            stack.append(a - b)
            ip += 1
            continue
        if opcode == OPCODES["imul"]:
            b = stack.pop()
            a = stack.pop()
            stack.append(a * b)
            ip += 1
            continue
        if opcode == OPCODES["idiv"]:
            b = stack.pop()
            a = stack.pop()
            stack.append(a // b)
            ip += 1
            continue
        if opcode == OPCODES["print"]:
            outputs.append(stack.pop())
            ip += 1
            continue
        if opcode == OPCODES["goto"]:
            ip = arg
            continue
        if opcode == OPCODES["if_icmpgt"]:
            b = stack.pop()
            a = stack.pop()
            ip = arg if a > b else ip + 1
            continue
        if opcode == OPCODES["if_icmple"]:
            b = stack.pop()
            a = stack.pop()
            ip = arg if a <= b else ip + 1
            continue
        if opcode == OPCODES["read_int"]:
            if input_pos >= len(inputs):
                raise RuntimeError("MiniJava read_int past end of input")
            stack.append(inputs[input_pos])
            input_pos += 1
            ip += 1
            continue
        raise RuntimeError(f"Unsupported MiniJava opcode {opcode}")


def run_chain(program: MiniJavaProgram, inputs: list[int]) -> list[int]:
    minic_source = MINIC_VM.read_text(encoding="utf-8")
    minic_ast = MiniCParser(minic_source).parse()
    env = {
        "program_ops": list(program.ops),
        "program_args": list(program.args),
        "locals": [0] * program.local_count,
        "stack": [],
        "inputs": list(inputs),
        "input_pos": 0,
    }
    runtime = MiniCRuntime(minic_ast, env)
    return runtime.run()


def builtin_program_names() -> list[str]:
    return sorted(path.stem for path in PROGRAMS.glob("*.mjasm"))


def load_program(name: str) -> MiniJavaProgram:
    path = PROGRAMS / f"{name}.mjasm"
    if not path.exists():
        raise FileNotFoundError(f"Unknown program {name!r}; available: {', '.join(builtin_program_names())}")
    return assemble_minijava(path)


def verify_program(name: str, inputs: list[int]) -> tuple[list[int], list[int]]:
    program = load_program(name)
    direct = run_minijava_direct(program, inputs)
    chained = run_chain(program, inputs)
    if direct != chained:
        raise AssertionError(
            f"Semantic mismatch for {name}: direct={direct}, chain={chained}"
        )
    return direct, chained


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    run_parser = sub.add_parser("run", help="Run a MiniJava program through the full chain")
    run_parser.add_argument("program", choices=builtin_program_names())
    run_parser.add_argument("inputs", nargs="*", type=int)

    direct_parser = sub.add_parser("direct", help="Run the MiniJava program directly in Python")
    direct_parser.add_argument("program", choices=builtin_program_names())
    direct_parser.add_argument("inputs", nargs="*", type=int)

    verify_parser = sub.add_parser("verify", help="Compare direct and chained execution")
    verify_parser.add_argument("program", nargs="?", choices=builtin_program_names())
    verify_parser.add_argument("inputs", nargs="*", type=int)

    args = parser.parse_args(argv)

    if args.command == "run":
        output = run_chain(load_program(args.program), args.inputs)
        print(" ".join(str(x) for x in output))
        return 0

    if args.command == "direct":
        output = run_minijava_direct(load_program(args.program), args.inputs)
        print(" ".join(str(x) for x in output))
        return 0

    if args.command == "verify":
        if args.program:
            direct, _ = verify_program(args.program, args.inputs)
            print(f"verified {args.program}: {' '.join(str(x) for x in direct)}")
            return 0
        samples = {
            "sum_to_n": [10],
            "factorial": [6],
            "double_input": [21],
        }
        for name, sample_inputs in samples.items():
            direct, _ = verify_program(name, sample_inputs)
            print(f"verified {name} {sample_inputs}: {' '.join(str(x) for x in direct)}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
