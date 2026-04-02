# Agentic Quine N Proglang

This repository studies **cross-language interpreter chains** and adjacent relay constructions.

The main result is a formal and executable generalization of the "pure triple-interpreter chain" idea from [`acherm/agentic-arnoldc`](https://github.com/acherm/agentic-arnoldc): instead of treating the work as a quine curiosity, this repository treats it as an **`N`-language semantic tower**.

At a high level, the project asks:

> how can a fixed artifact in language `L0` run a fixed artifact in `L1`, which runs a fixed artifact in `L2`, and so on, until an `LN` program supplied only at runtime is executed correctly?

The answer is formalized, instantiated for several language families, and prototyped with runnable chains.

## Repository Overview

There are three major threads in the repository:

1. **formalization**
   - what an `N`-language interpreter chain is
   - how to classify specialized vs generic chains
   - how to define a strong notion of "purity"
2. **general-purpose PL instantiations**
   - practical subset-based towers using language families such as Python, C, Java, JavaScript, Ruby, Lua, and Perl
3. **esolang instantiations**
   - a more source-faithful and ambitious `Whitespace -> FALSE -> FRACTRAN` chain
   - external oracle checking against `Rfractran`
   - compiled register-machine workloads targeting FRACTRAN

There is also an older small relay artifact:

- [relay.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/relay.py)
- [relay.rb](/Users/mathieuacher/SANDBOX/quine-N-proglang/relay.rb)
- [relay.js](/Users/mathieuacher/SANDBOX/quine-N-proglang/relay.js)

but the repository is now primarily about **interpreter chains**, not quine relays.

## Core Documents

### Formal Framework

- [INTERPRETER_CHAIN_FORMALIZATION.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/INTERPRETER_CHAIN_FORMALIZATION.md)

This is the theoretical center of the repository. It defines:

- languages `L0 ... LN`
- generic interpreter stages
- specialized stages
- mixed chains
- the distinction between **source preservation** and **semantic preservation**
- the stronger classification:
  - **logic-generic**
  - **artifact-fixed**
  - **runtime-fed**

The repository’s notion of a **strongly pure chain** is:

- every stage is logic-generic
- every stage is artifact-fixed
- every stage is runtime-fed

This lets the ArnoldC-style "pure triple chain" be positioned more precisely:

- not primarily as a quine
- but as a **semantic tower of fixed interpreters**

### Related-Work Positioning

The framework also positions the work relative to:

- **quine relays**
- **polyglot quines**
- **bootstrap ladders**
- **partial evaluation / Futamura-style specialization**

The main distinction is:

- a quine relay preserves or reconstructs **source**
- an interpreter chain preserves **behavior**

So the closest conceptual relatives are often **bootstrap pipelines** and **interpreter specialization**, not classical quines.

## General-Purpose PL Prototypes

### `N = 3`: Python -> MiniC -> MiniJava

- [PYTHON_C_JAVA_CHAIN.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/PYTHON_C_JAVA_CHAIN.md)
- [py_c_java_chain/chain.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/py_c_java_chain/chain.py)
- [py_c_java_chain/minijava_vm.mc](/Users/mathieuacher/SANDBOX/quine-N-proglang/py_c_java_chain/minijava_vm.mc)

This prototype shows how to instantiate the framework with general-purpose language families in a practical way:

- real Python at the top
- a fixed C-shaped source subset in the middle
- a fixed Java-shaped bytecode interpreter below
- runtime bottom programs only

The important engineering decision is to cut at **executable semantic boundaries**:

- use a C-like source subset rather than full ISO C
- use Java-like bytecode rather than full Java source

This keeps the chain runnable while preserving the semantic shape of `Python -> C -> Java`.

Current sample workloads include:

- `sum_to_n`
- `factorial`
- `double_input`

Verification:

```sh
python3 py_c_java_chain/chain.py verify
```

### `N = 4`: JavaScript -> MiniRuby -> MiniLua -> MiniPerl

- [JS_RUBY_LUA_PERL_CHAIN.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/JS_RUBY_LUA_PERL_CHAIN.md)
- [js_ruby_lua_perl_chain/chain.js](/Users/mathieuacher/SANDBOX/quine-N-proglang/js_ruby_lua_perl_chain/chain.js)
- [js_ruby_lua_perl_chain/lua_vm.rbmini](/Users/mathieuacher/SANDBOX/quine-N-proglang/js_ruby_lua_perl_chain/lua_vm.rbmini)
- [js_ruby_lua_perl_chain/perl_vm.luasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/js_ruby_lua_perl_chain/perl_vm.luasm)

This prototype extends the idea from `N = 3` to `N = 4`:

```text
JavaScript -> MiniRuby -> MiniLua -> MiniPerl
```

It demonstrates that the framework is not just "host + one VM":

- multiple fixed interpreters can be stacked
- each layer can use a different machine model
- the bottom program can still remain runtime data

Current sample workloads include:

- `sum_to_n`
- `factorial`
- `triple`

Verification:

```sh
node js_ruby_lua_perl_chain/chain.js verify
```

## Esolang Prototype

### `N = 3`: Whitespace -> FALSE -> FRACTRAN

- [WHITESPACE_FALSE_FRACTRAN_CHAIN.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/WHITESPACE_FALSE_FRACTRAN_CHAIN.md)
- [WHITESPACE_FALSE_FRACTRAN_STATUS.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/WHITESPACE_FALSE_FRACTRAN_STATUS.md)
- [ws_false_fractran_chain/chain.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/chain.py)
- [ws_false_fractran_chain/source_langs.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/source_langs.py)
- [ws_false_fractran_chain/false_vm.ws](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.ws)
- [ws_false_fractran_chain/fractran_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_vm.false)
- [ws_false_fractran_chain/fractran_trace_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_trace_vm.false)

This is the most ambitious current prototype.

It uses three Turing-complete esolangs with very different computational styles:

- **Whitespace**: control-flow and memory encoded in spaces, tabs, and newlines
- **FALSE**: concatenative stack programming with variables and blocks
- **FRACTRAN**: arithmetic rewriting by ordered fractions

The current implementation is source-faithful in an important sense:

- the top interpreter artifact is raw Whitespace source
- the middle interpreter artifact is raw FALSE source
- the bottom program is raw `.frac` text

The practical execution path is:

```text
Python host
  -> fixed raw Whitespace artifact
  -> fixed raw FALSE artifact
  -> runtime FRACTRAN program
  -> runtime integer input
```

Under the formal framework, this chain is **strongly pure**:

- logic-generic
- artifact-fixed
- runtime-fed

with two explicit remaining qualifications:

- Python still hosts the outermost layer
- the Whitespace level implements a bounded useful subset of FALSE, not all of FALSE

### Why This Prototype Matters

This chain is more than a toy arithmetic demo.

It now supports:

- handwritten FRACTRAN programs
- bounded trace semantics for nonterminating FRACTRAN workloads
- cross-interpreter oracle checking against `Rfractran`
- compiled workloads from a register-machine compiler

### Current Esolang Workloads

Handwritten FRACTRAN programs:

- [strip_twos.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/strip_twos.frac)
- [halve_then_triple.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/halve_then_triple.frac)
- [quarter_then_five.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/quarter_then_five.frac)
- [multiply.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/multiply.frac)
- [prime_generator.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/prime_generator.frac)

Compiled FRACTRAN targets:

- [register_machine.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/register_machine.py)
- [power_of_two.mrm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/machines/power_of_two.mrm)
- [fibonacci.mrm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/machines/fibonacci.mrm)
- [FRACTRAN_REGISTER_MACHINE_COMPILER.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/FRACTRAN_REGISTER_MACHINE_COMPILER.md)

Verified outcomes include:

- `strip_twos(40) -> 5`
- `halve_then_triple(14) -> 21`
- `quarter_then_five(28) -> 35`
- `multiply(72) -> 15625 = 5^6`
- `multiply(432) -> 244140625 = 5^12`
- prime-generation trace agreement for 4000 steps, yielding first primes `2 3 5 7 11`
- compiled `power_of_two`
- compiled `fibonacci`

### Cross-Interpreter Oracle

There does not appear to be a canonical official FRACTRAN interpreter distributed by Conway, so the external oracle used here is the CRAN package `Rfractran`.

The strongest regression entry point is:

```sh
python3 ws_false_fractran_chain/test_with_rfractran.py
```

This checks:

1. direct workload semantics in Python
2. direct FRACTRAN semantics in Python
3. external FRACTRAN execution through `Rfractran`
4. the full `Whitespace -> FALSE -> FRACTRAN` chain

### Current Practical Status

The raw Whitespace host became expensive during the source-faithfulness upgrades, but the practical path was restored by:

- correcting raw FALSE conditional operand order in the Whitespace VM
- correcting cached FALSE logical-AND semantics
- using a **validated fast host path** that checks [false_vm.wsasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.wsasm) compiles exactly to [false_vm.ws](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.ws), then runs a compiled wsasm runtime with pre-seeded token caches

So the current result is:

> a source-faithful and practically runnable triple interpreter tower exists for Whitespace, FALSE, and FRACTRAN, with oracle-backed validation and nontrivial compiled workloads.

## How To Run

### Formalization and Documents

Read:

- [INTERPRETER_CHAIN_FORMALIZATION.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/INTERPRETER_CHAIN_FORMALIZATION.md)
- [PYTHON_C_JAVA_CHAIN.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/PYTHON_C_JAVA_CHAIN.md)
- [JS_RUBY_LUA_PERL_CHAIN.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/JS_RUBY_LUA_PERL_CHAIN.md)
- [WHITESPACE_FALSE_FRACTRAN_CHAIN.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/WHITESPACE_FALSE_FRACTRAN_CHAIN.md)
- [WHITESPACE_FALSE_FRACTRAN_STATUS.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/WHITESPACE_FALSE_FRACTRAN_STATUS.md)

### Relay

```sh
python3 generate_chain.py
./verify.sh
```

### Python -> MiniC -> MiniJava

```sh
python3 py_c_java_chain/chain.py verify
python3 py_c_java_chain/chain.py run factorial 6
```

### JavaScript -> MiniRuby -> MiniLua -> MiniPerl

```sh
node js_ruby_lua_perl_chain/chain.js verify
node js_ruby_lua_perl_chain/chain.js run factorial 6
```

### Whitespace -> FALSE -> FRACTRAN

```sh
python3 ws_false_fractran_chain/chain.py verify
python3 ws_false_fractran_chain/chain.py multiply 3 2
python3 ws_false_fractran_chain/chain.py prime-demo 5
python3 ws_false_fractran_chain/test_with_rfractran.py
python3 ws_false_fractran_chain/register_machine.py verify power_of_two 5 0 0
python3 ws_false_fractran_chain/register_machine.py verify fibonacci 7 0 0 0 0 0
```

## Main Takeaways

This repository establishes a few concrete points.

- The ArnoldC-style "pure triple chain" idea generalizes cleanly to **`N`-language interpreter chains**.
- The right invariant is usually **semantic preservation**, not source reproduction.
- A useful purity notion for such chains is:
  - logic-generic
  - artifact-fixed
  - runtime-fed
- General-purpose PL towers are practical when cut at executable subset or bytecode boundaries.
- Esolang towers can be pushed surprisingly far, including raw-source artifacts, external oracle checking, and compiled targets.

## Current Limits

What is not claimed here:

- full source completeness for Python, C, Java, Ruby, Lua, Perl, Whitespace, or FALSE
- a fully closed self-hosting tower with no Python outside the chain
- a canonical official FRACTRAN interpreter standard
- large-scale performance optimization beyond what was needed to restore practical validation

The current state is better described as:

> a research and prototype repository on `N`-language interpreter towers, with both formal and executable evidence.
