# Register Machine -> FRACTRAN Compiler

This note adds a more ambitious FRACTRAN result on top of the existing [Whitespace -> FALSE -> FRACTRAN chain](/Users/mathieuacher/SANDBOX/quine-N-proglang/WHITESPACE_FALSE_FRACTRAN_CHAIN.md).

Instead of hand-writing every FRACTRAN program, we now compile a tiny counter machine into FRACTRAN and then run the compiled FRACTRAN program through:

1. a direct counter-machine interpreter,
2. direct FRACTRAN in Python,
3. the external `Rfractran` interpreter,
4. the full Whitespace -> FALSE -> FRACTRAN chain.

## Machine Model

The source machine is a small Minsky-style register machine with instructions:

- `inc r target`
- `decjz r nonzero_target zero_target`
- `halt`

Registers hold non-negative integers.

The implementation is in [register_machine.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/register_machine.py), and the first sample machine is:

- [power_of_two.mrm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/machines/power_of_two.mrm)

It computes `2^n` from input register `0 = n`, using a nested-loop doubling routine.

The second sample machine is:

- [fibonacci.mrm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/machines/fibonacci.mrm)

It computes the Fibonacci recurrence in unary registers. Starting from `(a, b) = (0, 1)`, each loop iteration transforms:

```text
(a, b) -> (b, a + b)
```

using explicit copy, restore, clear, and transfer phases. On input register `0 = n`, it halts with:

```text
register 1 = F_n
register 2 = F_(n+1)
```

## Compilation Scheme

Let:

- `R_i` be the prime assigned to register `i`,
- `Q_L` be the prime assigned to control state `L`,
- `T_L` be a temporary prime used by `decjz` at label `L`.

The machine state is encoded as:

```text
Q_pc * product_i R_i^(value_i)
```

Compilation is:

### Increment

For:

```text
L: inc r K
```

emit the FRACTRAN fraction:

```text
(Q_K * R_r) / Q_L
```

This changes state from `L` to `K` and increments register `r`.

### Decrement-or-zero

For:

```text
L: decjz r K Z
```

emit three FRACTRAN fractions in order:

```text
T_L / (Q_L * R_r)
Q_K / T_L
Q_Z / Q_L
```

Semantics:

- if `R_r` is present, the first fraction applies, decrementing `r` and entering temporary state `T_L`
- then the second fraction transfers control to `K`
- if `R_r` is absent, the first fraction does not apply, so the third fraction fires and transfers control to `Z`

This is the key observation: ordered FRACTRAN fractions make zero-testing possible through precedence.

### Halt

`halt` emits no outgoing fraction. FRACTRAN stops naturally.

## Example

The nested-loop machine [power_of_two.mrm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/machines/power_of_two.mrm) computes:

```text
n -> 2^n
```

For example:

- input registers `(5, 0, 0)`
- output registers `(0, 32, 0)`

The recurrence machine [fibonacci.mrm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/machines/fibonacci.mrm) computes:

```text
n -> (F_n, F_(n+1))
```

For example:

- input registers `(7, 0, 0, 0, 0, 0)`
- output registers `(0, 13, 21, 0, 0, 0)`

## Running It

Verify the compiled machine against all four semantics:

```sh
python3 ws_false_fractran_chain/register_machine.py verify power_of_two 5 0 0
```

```sh
python3 ws_false_fractran_chain/register_machine.py verify fibonacci 7 0 0 0 0 0
```

Emit the compiled FRACTRAN program:

```sh
python3 ws_false_fractran_chain/register_machine.py emit power_of_two
```

## Why This Is More Ambitious

This moves the FRACTRAN layer from "interesting handwritten programs" to "a target for compiled control flow."

That matters because it shows:

- FRACTRAN can host structured branching and nested loops through compilation,
- FRACTRAN can host a stateful recurrence whose update requires preserving and rotating multiple values,
- the Whitespace -> FALSE -> FRACTRAN chain can execute **compiled** lower-level programs,
- the oracle comparison can still be maintained against `Rfractran`.

So the bottom layer is no longer just a puzzle artifact. It becomes a compilation target.
