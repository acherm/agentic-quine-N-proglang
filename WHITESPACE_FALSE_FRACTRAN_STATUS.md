# Current Status of the Whitespace -> FALSE -> FRACTRAN Chain

This note records the **current technical status** of the [Whitespace -> FALSE -> FRACTRAN prototype](/Users/mathieuacher/SANDBOX/quine-N-proglang/WHITESPACE_FALSE_FRACTRAN_CHAIN.md).

It answers a narrower question than the design notes:

> what exactly is implemented today, what notion of purity it satisfies, and what has actually been verified end to end?

## 1. Current Verdict

The current implementation is:

- **strongly pure under the normalized interpreter-chain model** from [INTERPRETER_CHAIN_FORMALIZATION.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/INTERPRETER_CHAIN_FORMALIZATION.md),
- **not source-faithful** to full canonical Whitespace and FALSE,
- **not self-hosting**, because the outermost host is still Python.

So the correct statement today is:

```text
Python host -> fixed MiniWhitespace interpreter -> fixed MiniFALSE interpreter -> runtime FRACTRAN program
```

not:

```text
raw Whitespace source -> raw FALSE source -> raw FRACTRAN source
```

## 2. Exact Architecture

The executable implementation is in:

- [chain.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/chain.py)
- [false_vm.wsasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.wsasm)
- [fractran_vm.fasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_vm.fasm)
- [fractran_trace_vm.fasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_trace_vm.fasm)

The stages are:

1. Python interprets a normalized **MiniWhitespace** assembly.
2. The fixed MiniWhitespace artifact interprets a normalized **MiniFALSE** bytecode program.
3. The fixed MiniFALSE artifact interprets a **MiniFRACTRAN** program supplied at runtime.
4. The bottom FRACTRAN program consumes a runtime integer input.

The chain therefore has two fixed interpreter artifacts and one variable bottom-layer artifact.

## 3. What Is Fixed

At the time of this note, the fixed parts are:

- [false_vm.wsasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.wsasm): the top interpreter artifact
- [fractran_vm.fasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_vm.fasm): the halting FRACTRAN interpreter
- [fractran_trace_vm.fasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_trace_vm.fasm): the bounded-trace FRACTRAN interpreter

Concrete implementation facts:

- the MiniWhitespace host exposes **24** operations,
- the MiniFALSE bytecode exposes **16** opcodes,
- the halting FRACTRAN VM assembles to **37** MiniFALSE instructions,
- the trace FRACTRAN VM assembles to **47** MiniFALSE instructions.

These artifacts are unchanged across workloads. Only the FRACTRAN program and the user input vary.

## 4. Purity Classification

Under the formal criteria:

- **logic-generic**: yes
- **artifact-fixed**: yes
- **runtime-fed**: yes

So the chain is **strongly pure** in the formal sense.

But there are two important qualifications.

### 4.1 Normalized, Not Raw, Languages

The top two stages are not full parsers for the canonical surface languages:

- Whitespace is represented as readable assembly, not literal space/tab/newline syntax,
- FALSE is represented as numeric bytecode, not raw FALSE source text,
- FRACTRAN is represented directly as integer numerator/denominator lists.

So the purity claim applies to:

```text
MiniWhitespace -> MiniFALSE -> MiniFRACTRAN
```

not to the unqualified historical languages in their original surface forms.

### 4.2 Hosted, Not Closed

The tower is executed by Python in [chain.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/chain.py).

That means the prototype is:

- a genuine fixed triple interpreter tower **inside the model**,
- but not a closed esolang-only artifact.

## 5. What Runs Today

### 5.1 Handwritten FRACTRAN Programs

The current handwritten FRACTRAN programs are:

- [strip_twos.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/strip_twos.frac)
- [halve_then_triple.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/halve_then_triple.frac)
- [quarter_then_five.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/quarter_then_five.frac)
- [multiply.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/multiply.frac)
- [prime_generator.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/prime_generator.frac)

Verified outcomes include:

- `strip_twos(40) -> 5`
- `halve_then_triple(14) -> 21`
- `quarter_then_five(28) -> 35`
- multiplication encoded as `2^a * 3^b -> 5^(a*b)`
- Conway prime generation with the first extracted primes `2 3 5 7 11`

### 5.2 Compiled Register-Machine Workloads

The repository also contains a compiler from a tiny register machine into FRACTRAN:

- [register_machine.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/register_machine.py)

The current machines are:

- [power_of_two.mrm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/machines/power_of_two.mrm)
- [fibonacci.mrm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/machines/fibonacci.mrm)

Compiled sizes:

- `power_of_two` compiles to **13** FRACTRAN fractions
- `fibonacci` compiles to **33** FRACTRAN fractions

This is a material step up from single-purpose handwritten fractions: the bottom layer is now a target for compiled control flow.

## 6. Verification Status

The strongest regression entry point is:

```sh
python3 ws_false_fractran_chain/test_with_rfractran.py
```

This compares four semantics:

1. direct semantics of the workload in Python,
2. direct FRACTRAN execution in Python,
3. external FRACTRAN execution via `Rfractran`,
4. the full MiniWhitespace -> MiniFALSE -> FRACTRAN chain.

Current verified cases:

- `strip_twos(40) -> 5`
- `halve_then_triple(14) -> 21`
- `quarter_then_five(28) -> 35`
- `multiply(72) -> 15625 = 5^6`
- `multiply(432) -> 244140625 = 5^12`
- `prime_generator(2)` agrees with `Rfractran` for a **4000-step** trace prefix
- compiled `power_of_two(5) -> [0, 32, 0]`
- compiled `power_of_two(6) -> [0, 64, 0]`
- compiled `fibonacci(7) -> [0, 13, 21, 0, 0, 0]`
- compiled `fibonacci(8) -> [0, 21, 34, 0, 0, 0]`

For FRACTRAN specifically, there does not appear to be a canonical official interpreter distributed by Conway, so the external oracle here is the CRAN package `Rfractran`.

## 7. What Is Not Implemented

The following stronger claims would be false today:

- "this is a raw Whitespace interpreter running raw FALSE source"
- "this is a fully source-faithful Whitespace -> FALSE -> FRACTRAN tower"
- "the whole system is closed within esolangs"

Likewise, the current compiler target is still a small Minsky-style register machine, not a richer source language.

## 8. Practical Meaning of the Current Result

The result that is genuinely established today is:

> a fixed, runtime-fed, cross-validated triple interpreter tower exists for normalized Whitespace-like, FALSE-like, and FRACTRAN-like machines, and it can execute both handwritten FRACTRAN workloads and compiled FRACTRAN programs.

That is already enough to support the main theoretical point of the repository:

- the tower architecture is real,
- the purity criterion is satisfied at the normalized machine level,
- the bottom language can host nontrivial computation and compilation targets.

## 9. Next Technical Step

If the goal is a stricter notion of purity, the next milestones are clear:

1. replace `MiniWhitespace` assembly by actual Whitespace concrete syntax,
2. replace `MiniFALSE` bytecode by actual FALSE source parsing,
3. reduce Python to orchestration only, or eliminate it entirely,
4. keep the existing oracle-based regression suite while raising fidelity.

That would move the project from "pure in the formal normalized sense" toward "pure in the language-faithful artifact sense."
