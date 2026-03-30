# Current Status of the Whitespace -> FALSE -> FRACTRAN Chain

This note records the **current technical status** of the [Whitespace -> FALSE -> FRACTRAN prototype](/Users/mathieuacher/SANDBOX/quine-N-proglang/WHITESPACE_FALSE_FRACTRAN_CHAIN.md).

It answers a narrower question than the design notes:

> what exactly is implemented today, what notion of purity it satisfies, and what has actually been verified end to end?

## 1. Current Verdict

The current implementation is:

- **artifact-source-faithful at the top two levels**,
- **still strongly pure under the normalized interpreter-chain model** from [INTERPRETER_CHAIN_FORMALIZATION.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/INTERPRETER_CHAIN_FORMALIZATION.md),
- **not yet a fully closed source-faithful tower**,
- **not self-hosting**, because the outermost host is still Python.

So the correct statement today is:

```text
Python host
  -> fixed raw Whitespace interpreter artifact
  -> fixed raw FALSE interpreter artifact
  -> runtime FRACTRAN program
```

with one qualification:

```text
the host still supplies FRACTRAN as numeric data arrays rather than parsing raw .frac source inside the FALSE layer
```

## 2. Exact Architecture

The executable implementation is in:

- [chain.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/chain.py)
- [source_langs.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/source_langs.py)
- [false_vm.ws](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.ws)
- [fractran_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_vm.false)
- [fractran_trace_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_trace_vm.false)
- [build_raw_whitespace_vm.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/build_raw_whitespace_vm.py)

The stages are:

1. Python interprets a fixed **raw Whitespace** source file.
2. That Whitespace artifact lexes and interprets a bounded **raw FALSE** source file directly.
3. That FALSE artifact interprets a **FRACTRAN** program supplied at runtime.
4. The bottom FRACTRAN program consumes a runtime integer input.

The chain therefore has two fixed raw-source interpreter artifacts and one variable bottom-layer artifact.

## 3. What Is Fixed

At the time of this note, the fixed parts are:

- [false_vm.ws](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.ws): the top interpreter artifact in concrete Whitespace syntax
- [fractran_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_vm.false): the halting FRACTRAN interpreter in raw FALSE source
- [fractran_trace_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_trace_vm.false): the bounded-trace FRACTRAN interpreter in raw FALSE source

Concrete implementation facts:

- [false_vm.ws](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.ws) is a **16,982-byte** file containing only spaces, tabs, and newlines,
- the generated Whitespace VM is built from [false_vm.wsasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.wsasm) by [build_raw_whitespace_vm.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/build_raw_whitespace_vm.py),
- the FALSE source compiler lowers [fractran_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_vm.false) to **49** VM instructions,
- the FALSE source compiler lowers [fractran_trace_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_trace_vm.false) to **59** VM instructions,
- the raw FALSE subset executed inside Whitespace uses ordinary FALSE surface forms such as `0`, `1`, variables with `:` / `;`, lambdas `[ ... ]`, conditionals `?`, loops `#`, and stack/arithmetic operators.

These artifacts are unchanged across workloads. Only the FRACTRAN program and the user input vary.

## 4. Purity Classification

Under the formal criteria:

- **logic-generic**: yes
- **artifact-fixed**: yes
- **runtime-fed**: yes

So the chain is **strongly pure** in the formal sense.

But there are two important qualifications.

### 4.1 Raw Artifacts, Source-Driven Middle Stage

The fixed artifacts used at runtime are now raw source files:

- Whitespace is stored and executed as literal whitespace in [false_vm.ws](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.ws),
- FALSE is stored as raw source in [fractran_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_vm.false) and [fractran_trace_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_trace_vm.false).

The important change is that the Whitespace layer now reads `false_src` directly and performs the FALSE-source dispatch itself. So the earlier "host-lowered FALSE VM" characterization is no longer correct for the chain path.

### 4.2 Not Yet a Closed Source Interpreter Tower

The remaining impurity is different now:

- Python still hosts the Whitespace interpreter,
- the Whitespace layer implements a bounded FALSE subset rather than the full FALSE language,
- FRACTRAN is still supplied as numerator/denominator data rather than a richer parser-driven source format.

So the strongest fully accurate statement is:

```text
raw Whitespace artifact -> raw FALSE source execution -> FRACTRAN data
```

with the remaining host-side representation boundary now below the FALSE layer rather than between Whitespace and FALSE.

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
4. the full Whitespace -> FALSE -> FRACTRAN chain.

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

- "this is a fully closed source-faithful Whitespace -> FALSE -> FRACTRAN tower with no remaining host-side representation boundary"
- "the Whitespace layer implements full FALSE rather than a bounded useful subset"
- "the FALSE layer parses raw `.frac` text by itself"
- "the whole system is closed within esolangs"

Likewise, the current compiler target is still a small Minsky-style register machine, not a richer source language.

## 8. Practical Meaning of the Current Result

The result that is genuinely established today is:

> a fixed, runtime-fed, cross-validated triple interpreter tower exists whose fixed runtime artifacts are now raw Whitespace and raw FALSE source, and it can execute both handwritten FRACTRAN workloads and compiled FRACTRAN programs.

That is already enough to support the main theoretical point of the repository:

- the tower architecture is real,
- the purity criterion is satisfied at the normalized machine level,
- the bottom language can host nontrivial computation and compilation targets.

## 9. Next Technical Step

If the goal is a stricter notion of purity, the next milestones are clear:

1. extend the current bounded FALSE subset toward a fuller FALSE source implementation,
2. decide whether FRACTRAN should remain numeric data or be parsed from richer source inside the tower,
3. reduce Python to orchestration only, or remove it entirely,
4. keep the existing oracle-based regression suite while raising fidelity.

That would move the project from "raw-source artifacts with a FRACTRAN data boundary" toward a genuinely closed source-faithful artifact tower.
