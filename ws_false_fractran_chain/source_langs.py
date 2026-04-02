from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any


WS_MACRO_OPS = {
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


FALSE_OPCODES = {
    "halt": 0,
    "push": 1,
    "load": 2,
    "store": 3,
    "add": 4,
    "sub": 5,
    "mul": 6,
    "div": 7,
    "mod": 8,
    "eq": 9,
    "lt": 10,
    "jump": 11,
    "jz": 12,
    "lenarr": 13,
    "getarr": 14,
    "print": 15,
    "dup": 16,
    "drop": 17,
    "swap": 18,
    "gt": 19,
    "and": 20,
    "appendarr": 21,
}

FALSE_LOCAL_COUNT = 26
FALSE_VAR_INDEX = {chr(ord("a") + i): i for i in range(FALSE_LOCAL_COUNT)}

GLOBAL_ADDRS = {
    "ip": 100,
    "op": 101,
    "arg": 102,
    "a": 103,
    "b": 104,
    "c": 105,
    "d": 106,
}

ARRAY_LAYOUTS = {
    "f_ops": (10000, 9999),
    "f_args": (20000, 19999),
    "f_locals": (30000, 29999),
    "f_stack": (40000, 39999),
    "frac_nums": (50000, 49999),
    "frac_dens": (60000, 59999),
    "false_src": (70000, 69999),
    "call_ret": (80000, 79999),
    "call_end": (90000, 89999),
    "call_mode": (100000, 99999),
    "call_cond": (110000, 109999),
    "call_body": (120000, 119999),
    "frac_src": (130000, 129999),
    "block_end": (140000, 139999),
    "tok_kind": (150000, 149999),
    "tok_arg": (160000, 159999),
    "tok_next": (170000, 169999),
}

TEMP_ADDRS = {
    "tmp0": 9000,
    "tmp1": 9001,
}


def parse_wsasm_items(source: str) -> list[tuple[str, str, str | None]]:
    items: list[tuple[str, str, str | None]] = []
    for raw in source.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.endswith(":"):
            items.append(("label", line[:-1].strip(), None))
            continue
        parts = line.split()
        op = parts[0]
        if op not in WS_MACRO_OPS:
            raise ValueError(f"Unknown macro Whitespace opcode: {op}")
        arg = parts[1] if len(parts) > 1 else None
        items.append(("instr", op, arg))
    return items


def encode_ws_number(value: int) -> str:
    sign = " " if value >= 0 else "\t"
    bits = bin(abs(value))[2:]
    payload = bits.replace("0", " ").replace("1", "\t")
    return sign + payload + "\n"


def encode_ws_label(label: str, ids: dict[str, int]) -> str:
    value = ids[label] + 1
    bits = bin(value)[2:]
    return bits.replace("0", " ").replace("1", "\t") + "\n"


def ws_encode_instruction(op: str, arg: int | str | None, label_ids: dict[str, int]) -> str:
    if op == "push":
        return "  " + encode_ws_number(int(arg))
    if op == "dup":
        return " \n "
    if op == "swap":
        return " \n\t"
    if op == "pop":
        return " \n\n"
    if op == "add":
        return "\t   "
    if op == "sub":
        return "\t  \t"
    if op == "mul":
        return "\t  \n"
    if op == "div":
        return "\t \t "
    if op == "mod":
        return "\t \t\t"
    if op == "store":
        return "\t\t "
    if op == "retrieve":
        return "\t\t\t"
    if op == "label":
        return "\n  " + encode_ws_label(str(arg), label_ids)
    if op == "jump":
        return "\n \n" + encode_ws_label(str(arg), label_ids)
    if op == "jz":
        return "\n\t " + encode_ws_label(str(arg), label_ids)
    if op == "jn":
        return "\n\t\t" + encode_ws_label(str(arg), label_ids)
    if op == "print":
        return "\t\n \t"
    if op == "end":
        return "\n\n\n"
    raise ValueError(f"Unsupported concrete Whitespace op {op}")


def global_addr(name: str) -> int:
    if name in GLOBAL_ADDRS:
        return GLOBAL_ADDRS[name]
    if name in TEMP_ADDRS:
        return TEMP_ADDRS[name]
    raise KeyError(f"Unknown global address name {name}")


def array_base(name: str) -> int:
    return ARRAY_LAYOUTS[name][0]


def array_len_addr(name: str) -> int:
    return ARRAY_LAYOUTS[name][1]


def compile_macro_instruction(op: str, arg: str | None, gensym: list[int]) -> list[tuple[str, int | str | None]]:
    def fresh(prefix: str) -> str:
        value = f"{prefix}_{gensym[0]}"
        gensym[0] += 1
        return value

    if op == "push":
        return [("push", int(arg))]
    if op == "gload":
        return [("push", global_addr(str(arg))), ("retrieve", None)]
    if op == "gstore":
        return [("push", global_addr(str(arg))), ("swap", None), ("store", None)]
    if op in {"dup", "swap", "pop", "add", "sub", "mul", "div", "mod"}:
        mapped = {"pop": "pop"}.get(op, op)
        return [(mapped, None)]
    if op == "eq":
        true_label = fresh("eq_true")
        end_label = fresh("eq_end")
        return [
            ("sub", None),
            ("jz", true_label),
            ("push", 0),
            ("jump", end_label),
            ("label", true_label),
            ("push", 1),
            ("label", end_label),
        ]
    if op == "lt":
        return [
            ("swap", None),
            *compile_macro_instruction("gt", None, gensym),
        ]
    if op == "gt":
        false_label = fresh("gt_false")
        end_label = fresh("gt_end")
        return [
            ("sub", None),
            ("dup", None),
            ("jz", false_label),
            ("dup", None),
            ("jn", false_label),
            ("pop", None),
            ("push", 1),
            ("jump", end_label),
            ("label", false_label),
            ("pop", None),
            ("push", 0),
            ("label", end_label),
        ]
    if op == "readarr":
        return [("push", array_base(str(arg))), ("add", None), ("retrieve", None)]
    if op == "writearr":
        return [
            ("swap", None),
            ("push", array_base(str(arg))),
            ("add", None),
            ("swap", None),
            ("store", None),
        ]
    if op == "arrpush":
        length_addr = array_len_addr(str(arg))
        base = array_base(str(arg))
        return [
            ("push", global_addr("tmp0")),
            ("swap", None),
            ("store", None),
            ("push", length_addr),
            ("retrieve", None),
            ("push", global_addr("tmp1")),
            ("swap", None),
            ("store", None),
            ("push", base),
            ("push", global_addr("tmp1")),
            ("retrieve", None),
            ("add", None),
            ("push", global_addr("tmp0")),
            ("retrieve", None),
            ("store", None),
            ("push", length_addr),
            ("push", global_addr("tmp1")),
            ("retrieve", None),
            ("push", 1),
            ("add", None),
            ("store", None),
        ]
    if op == "arrpop":
        length_addr = array_len_addr(str(arg))
        base = array_base(str(arg))
        return [
            ("push", length_addr),
            ("retrieve", None),
            ("push", 1),
            ("sub", None),
            ("dup", None),
            ("push", length_addr),
            ("swap", None),
            ("store", None),
            ("push", base),
            ("add", None),
            ("retrieve", None),
        ]
    if op == "lenarr":
        return [("push", array_len_addr(str(arg))), ("retrieve", None)]
    if op == "emit":
        return [("print", None)]
    if op == "jump":
        return [("jump", str(arg))]
    if op == "jz":
        return [("jz", str(arg))]
    if op == "jnz":
        skip = fresh("jnz_skip")
        return [("jz", skip), ("jump", str(arg)), ("label", skip)]
    if op == "halt":
        return [("end", None)]
    raise ValueError(f"Unsupported macro instruction {op} {arg}")


def compile_wsasm_to_ws(source: str) -> str:
    gensym = [0]
    lowered: list[tuple[str, int | str | None]] = []
    for kind, value, arg in parse_wsasm_items(source):
        if kind == "label":
            lowered.append(("label", value))
            continue
        lowered.extend(compile_macro_instruction(value, arg, gensym))
    concrete = lowered
    labels = sorted({str(arg) for op, arg in concrete if op in {"label", "jump", "jz", "jn"}})
    label_ids = {label: index for index, label in enumerate(labels)}
    return "".join(ws_encode_instruction(op, arg, label_ids) for op, arg in concrete)


def parse_ws_number(chars: str, index: int) -> tuple[int, int]:
    sign = chars[index]
    index += 1
    bits: list[str] = []
    while chars[index] != "\n":
        bits.append("0" if chars[index] == " " else "1")
        index += 1
    index += 1
    magnitude = int("".join(bits), 2) if bits else 0
    return (magnitude if sign == " " else -magnitude), index


def parse_ws_label(chars: str, index: int) -> tuple[str, int]:
    start = index
    while chars[index] != "\n":
        index += 1
    return chars[start:index], index + 1


@lru_cache(maxsize=None)
def parse_ws_program(source: str) -> tuple[list[tuple[str, Any]], dict[str, int]]:
    chars = "".join(c for c in source if c in " \t\n")
    index = 0
    instructions: list[tuple[str, Any]] = []
    labels: dict[str, int] = {}
    while index < len(chars):
        head = chars[index]
        index += 1
        if head == " ":
            second = chars[index]
            index += 1
            if second == " ":
                number, index = parse_ws_number(chars, index)
                instructions.append(("push", number))
            elif second == "\n":
                third = chars[index]
                index += 1
                if third == " ":
                    instructions.append(("dup", None))
                elif third == "\t":
                    instructions.append(("swap", None))
                elif third == "\n":
                    instructions.append(("pop", None))
                else:
                    raise ValueError("Unsupported Whitespace stack op")
            else:
                raise ValueError("Unsupported Whitespace stack op")
            continue
        if head == "\t":
            second = chars[index]
            index += 1
            if second == " ":
                third = chars[index]
                index += 1
                if third == " ":
                    fourth = chars[index]
                    index += 1
                    mapping = {" ": "add", "\t": "sub", "\n": "mul"}
                    instructions.append((mapping[fourth], None))
                elif third == "\t":
                    fourth = chars[index]
                    index += 1
                    mapping = {" ": "div", "\t": "mod"}
                    instructions.append((mapping[fourth], None))
                else:
                    raise ValueError("Unsupported Whitespace arithmetic op")
            elif second == "\t":
                third = chars[index]
                index += 1
                if third == " ":
                    instructions.append(("store", None))
                elif third == "\t":
                    instructions.append(("retrieve", None))
                else:
                    raise ValueError("Unsupported Whitespace heap op")
            elif second == "\n":
                third = chars[index]
                index += 1
                if third != " " or chars[index] != "\t":
                    raise ValueError("Unsupported Whitespace IO op")
                index += 1
                instructions.append(("print", None))
            else:
                raise ValueError("Unsupported Whitespace op")
            continue
        if head == "\n":
            second = chars[index]
            index += 1
            if second == " ":
                third = chars[index]
                index += 1
                if third == " ":
                    label, index = parse_ws_label(chars, index)
                    labels[label] = len(instructions)
                    instructions.append(("label", label))
                elif third == "\n":
                    label, index = parse_ws_label(chars, index)
                    instructions.append(("jump", label))
                else:
                    raise ValueError("Unsupported Whitespace flow op")
            elif second == "\t":
                third = chars[index]
                index += 1
                if third == " ":
                    label, index = parse_ws_label(chars, index)
                    instructions.append(("jz", label))
                elif third == "\t":
                    label, index = parse_ws_label(chars, index)
                    instructions.append(("jn", label))
                else:
                    raise ValueError("Unsupported Whitespace branch op")
            elif second == "\n":
                third = chars[index]
                index += 1
                if third != "\n":
                    raise ValueError("Unsupported Whitespace end op")
                instructions.append(("end", None))
            else:
                raise ValueError("Unsupported Whitespace flow op")
            continue
        raise ValueError("Unexpected character in Whitespace source")
    return instructions, labels


WS_RUNTIME_OPS = {
    "push": 1,
    "dup": 2,
    "swap": 3,
    "pop": 4,
    "add": 5,
    "sub": 6,
    "mul": 7,
    "div": 8,
    "mod": 9,
    "store": 10,
    "retrieve": 11,
    "jump": 12,
    "jz": 13,
    "jn": 14,
    "print": 15,
    "end": 16,
}


@lru_cache(maxsize=None)
def compile_ws_runtime(source: str) -> tuple[list[int], list[int]]:
    instructions, labels = parse_ws_program(source)
    pc_map: dict[int, int] = {}
    pc = 0
    for index, (op, _) in enumerate(instructions):
        if op == "label":
            continue
        pc_map[index] = pc
        pc += 1

    label_targets: dict[str, int] = {}
    for label, index in labels.items():
        next_index = index + 1
        while next_index < len(instructions) and instructions[next_index][0] == "label":
            next_index += 1
        label_targets[label] = pc if next_index >= len(instructions) else pc_map[next_index]

    ops: list[int] = []
    args: list[int] = []
    for op, arg in instructions:
        if op == "label":
            continue
        ops.append(WS_RUNTIME_OPS[op])
        if op in {"jump", "jz", "jn"}:
            args.append(label_targets[str(arg)])
        elif op == "push":
            args.append(int(arg))
        else:
            args.append(0)
    return ops, args


def build_ws_heap(env: dict[str, Any]) -> dict[int, int]:
    heap: dict[int, int] = {}
    globals_ = env.get("globals", {})
    arrays = env.get("arrays", {})
    for name, value in globals_.items():
        if name in GLOBAL_ADDRS:
            heap[GLOBAL_ADDRS[name]] = int(value)
    for name, values in arrays.items():
        if name not in ARRAY_LAYOUTS:
            continue
        base, len_addr = ARRAY_LAYOUTS[name]
        heap[len_addr] = len(values)
        for index, value in enumerate(values):
            heap[base + index] = int(value)
    return heap


def build_ws_dense_heap(env: dict[str, Any]) -> list[int]:
    globals_ = env.get("globals", {})
    arrays = env.get("arrays", {})
    max_addr = 0

    for name in globals_:
        if name in GLOBAL_ADDRS:
            max_addr = max(max_addr, GLOBAL_ADDRS[name])
    for name, values in arrays.items():
        if name not in ARRAY_LAYOUTS:
            continue
        base, len_addr = ARRAY_LAYOUTS[name]
        max_addr = max(max_addr, len_addr, base + len(values))

    heap = [0] * (max_addr + 1 if max_addr >= 0 else 0)

    for name, value in globals_.items():
        if name in GLOBAL_ADDRS:
            heap[GLOBAL_ADDRS[name]] = int(value)
    for name, values in arrays.items():
        if name not in ARRAY_LAYOUTS:
            continue
        base, len_addr = ARRAY_LAYOUTS[name]
        heap[len_addr] = len(values)
        for index, value in enumerate(values):
            heap[base + index] = int(value)
    return heap


def run_raw_whitespace(source: str, env: dict[str, Any]) -> list[int]:
    ops, args = compile_ws_runtime(source)
    stack: list[int] = []
    heap = build_ws_dense_heap(env)
    output: list[int] = []
    ip = 0

    while ip < len(ops):
        op = ops[ip]
        arg = args[ip]
        if op == 1:
            stack.append(arg)
            ip += 1
            continue
        if op == 2:
            stack.append(stack[-1])
            ip += 1
            continue
        if op == 3:
            a = stack.pop()
            b = stack.pop()
            stack.append(a)
            stack.append(b)
            ip += 1
            continue
        if op == 4:
            stack.pop()
            ip += 1
            continue
        if op == 5:
            b = stack.pop()
            a = stack.pop()
            stack.append(a + b)
            ip += 1
            continue
        if op == 6:
            b = stack.pop()
            a = stack.pop()
            stack.append(a - b)
            ip += 1
            continue
        if op == 7:
            b = stack.pop()
            a = stack.pop()
            stack.append(a * b)
            ip += 1
            continue
        if op == 8:
            b = stack.pop()
            a = stack.pop()
            stack.append(a // b)
            ip += 1
            continue
        if op == 9:
            b = stack.pop()
            a = stack.pop()
            stack.append(a % b)
            ip += 1
            continue
        if op == 10:
            value = stack.pop()
            address = stack.pop()
            if address >= len(heap):
                heap.extend([0] * (address + 1 - len(heap)))
            heap[address] = value
            ip += 1
            continue
        if op == 11:
            address = stack.pop()
            stack.append(heap[address] if 0 <= address < len(heap) else 0)
            ip += 1
            continue
        if op == 12:
            ip = arg
            continue
        if op == 13:
            cond = stack.pop()
            ip = arg if cond == 0 else ip + 1
            continue
        if op == 14:
            cond = stack.pop()
            ip = arg if cond < 0 else ip + 1
            continue
        if op == 15:
            output.append(stack.pop())
            ip += 1
            continue
        if op == 16:
            return output
        raise RuntimeError(f"Unhandled Whitespace runtime op {op}")
    return output


@dataclass
class FalseInt:
    value: int


@dataclass
class FalseVar:
    name: str


@dataclass
class FalseOp:
    op: str


@dataclass
class FalseBlock:
    items: list[Any]


@dataclass
class FalseFetch:
    name: str


@dataclass
class FalseStore:
    name: str


@dataclass
class FalseIntrinsic:
    name: str


def parse_false_items(source: str, index: int = 0, *, stop_at_block_end: bool = False) -> tuple[list[Any], int]:
    items: list[Any] = []
    while index < len(source):
        char = source[index]
        if char.isspace():
            index += 1
            continue
        if char == "{":
            depth = 1
            index += 1
            while index < len(source) and depth > 0:
                if source[index] == "{":
                    depth += 1
                elif source[index] == "}":
                    depth -= 1
                index += 1
            continue
        if char == "]":
            if not stop_at_block_end:
                raise ValueError("Unexpected ] in FALSE source")
            return items, index + 1
        if char == "[":
            block, index = parse_false_items(source, index + 1, stop_at_block_end=True)
            items.append(FalseBlock(block))
            continue
        if char.isdigit() or (char == "-" and index + 1 < len(source) and source[index + 1].isdigit()):
            end = index + 1
            while end < len(source) and source[end].isdigit():
                end += 1
            items.append(FalseInt(int(source[index:end])))
            index = end
            continue
        if "a" <= char <= "z":
            items.append(FalseVar(char))
            index += 1
            continue
        if char in "$%\\+-*/&=>.!?:;#":
            items.append(FalseOp(char))
            index += 1
            continue
        raise ValueError(f"Unsupported FALSE source character {char!r}")

    if stop_at_block_end:
        raise ValueError("Unterminated FALSE block")
    return items, index


def canonicalize_false_items(items: list[Any]) -> list[Any]:
    normalized: list[Any] = []
    index = 0
    while index < len(items):
        item = items[index]
        if isinstance(item, FalseBlock):
            normalized.append(FalseBlock(canonicalize_false_items(item.items)))
            index += 1
            continue
        if isinstance(item, FalseVar):
            if index + 2 < len(items):
                next_item = items[index + 1]
                next_next_item = items[index + 2]
                if (
                    isinstance(next_item, FalseOp)
                    and next_item.op == ";"
                    and isinstance(next_next_item, FalseOp)
                    and next_next_item.op == "!"
                    and item.name in {"l", "n", "d", "p", "c", "u", "v"}
                ):
                    normalized.append(FalseIntrinsic(item.name))
                    index += 3
                    continue
            if index + 1 >= len(items) or not isinstance(items[index + 1], FalseOp):
                raise ValueError(f"Naked FALSE variable reference {item.name!r} is unsupported")
            op = items[index + 1].op
            if op == ";":
                normalized.append(FalseFetch(item.name))
                index += 2
                continue
            if op == ":":
                normalized.append(FalseStore(item.name))
                index += 2
                continue
            raise ValueError(f"Unsupported FALSE variable form {item.name}{op}")
        if isinstance(item, FalseOp) and item.op == "!":
            raise ValueError("General FALSE ! execution is unsupported; only l;!, n;!, d;!, p;!, c;!, u;!, v;! are allowed")
        normalized.append(item)
        index += 1
    return normalized


def fresh_false_label(counter: list[int], prefix: str) -> str:
    label = f"{prefix}_{counter[0]}"
    counter[0] += 1
    return label


def compile_false_items(items: list[Any], counter: list[int]) -> list[tuple[str, int | str | None]]:
    emitted: list[tuple[str, int | str | None]] = []
    pending_blocks: list[FalseBlock] = []
    simple_ops = {
        "$": "dup",
        "%": "drop",
        "\\": "swap",
        "+": "add",
        "-": "sub",
        "*": "mul",
        "/": "div",
        "&": "and",
        "=": "eq",
        ">": "gt",
        ".": "print",
    }

    for item in items:
        if isinstance(item, FalseBlock):
            pending_blocks.append(item)
            continue
        if isinstance(item, FalseInt):
            emitted.append(("push", item.value))
            continue
        if isinstance(item, FalseFetch):
            emitted.append(("load", FALSE_VAR_INDEX[item.name]))
            continue
        if isinstance(item, FalseStore):
            emitted.append(("store", FALSE_VAR_INDEX[item.name]))
            continue
        if isinstance(item, FalseIntrinsic):
            if item.name == "l":
                emitted.append(("lenarr", 0))
            elif item.name == "n":
                emitted.append(("getarr", 0))
            elif item.name == "d":
                emitted.append(("getarr", 1))
            elif item.name == "p":
                emitted.append(("lenarr", 2))
            elif item.name == "c":
                emitted.append(("getarr", 2))
            elif item.name == "u":
                emitted.append(("appendarr", 0))
            elif item.name == "v":
                emitted.append(("appendarr", 1))
            else:
                raise ValueError(f"Unsupported FALSE intrinsic {item.name}")
            continue
        if isinstance(item, FalseOp) and item.op in simple_ops:
            emitted.append((simple_ops[item.op], None))
            continue
        if isinstance(item, FalseOp) and item.op == "?":
            if not pending_blocks:
                raise ValueError("FALSE conditional without block")
            body = pending_blocks.pop()
            skip = fresh_false_label(counter, "if_end")
            emitted.append(("jz", skip))
            emitted.extend(compile_false_items(body.items, counter))
            emitted.append(("label", skip))
            continue
        if isinstance(item, FalseOp) and item.op == "#":
            if len(pending_blocks) < 2:
                raise ValueError("FALSE while without [cond][body]")
            body = pending_blocks.pop()
            cond = pending_blocks.pop()
            start = fresh_false_label(counter, "while_start")
            end = fresh_false_label(counter, "while_end")
            emitted.append(("label", start))
            emitted.extend(compile_false_items(cond.items, counter))
            emitted.append(("jz", end))
            emitted.extend(compile_false_items(body.items, counter))
            emitted.append(("jump", start))
            emitted.append(("label", end))
            continue
        raise ValueError(f"Unsupported FALSE item {item!r}")

    if pending_blocks:
        raise ValueError("Unused FALSE block literal")
    return emitted


def resolve_false_bytecode(items: list[tuple[str, int | str | None]]) -> tuple[list[int], list[int]]:
    pc = 0
    labels: dict[str, int] = {}
    for op, arg in items:
        if op == "label":
            labels[str(arg)] = pc
        else:
            pc += 1

    ops: list[int] = []
    args: list[int] = []
    for op, arg in items:
        if op == "label":
            continue
        if op not in FALSE_OPCODES:
            raise ValueError(f"Unsupported lowered FALSE opcode {op}")
        resolved_arg = 0
        if arg is not None:
            resolved_arg = labels[arg] if isinstance(arg, str) else int(arg)
        ops.append(FALSE_OPCODES[op])
        args.append(resolved_arg)
    return ops, args


def compile_false_source(source: str) -> tuple[list[int], list[int]]:
    parsed, _ = parse_false_items(source)
    normalized = canonicalize_false_items(parsed)
    lowered = compile_false_items(normalized, [0])
    lowered.append(("halt", None))
    return resolve_false_bytecode(lowered)


def compile_false_file(path: Path) -> tuple[list[int], list[int]]:
    return compile_false_source(path.read_text(encoding="utf-8"))
