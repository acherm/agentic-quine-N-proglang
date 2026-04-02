# Whitespace -> FALSE -> FRACTRAN: An Esolang N=3 Instantiation

This document instantiates the framework in [INTERPRETER_CHAIN_FORMALIZATION.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/INTERPRETER_CHAIN_FORMALIZATION.md) for `N = 3`, using three **Turing-complete esoteric languages** that are explicitly different from MnM, Brainfuck, and ArnoldC:

- **Whitespace**
- **FALSE**
- **FRACTRAN**

These three are a good trio because they are all canonical esolangs, but they represent sharply different computational styles:

- **Whitespace**: stack + heap + control flow
- **FALSE**: concatenative stack language with variables and control
- **FRACTRAN**: arithmetic rewriting by ordered fractions

So this is not just a cosmetic replacement of one stack machine by another. It is a small tower across three distinct semantic idioms.

For the exact implementation status and the qualified meaning of "pure" in this prototype, see [WHITESPACE_FALSE_FRACTRAN_STATUS.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/WHITESPACE_FALSE_FRACTRAN_STATUS.md).

## 1. Instantiation

We instantiate the chain as:

```text
L0 = Whitespace
L1 = FALSE
L2 = FRACTRAN
```

with:

- `I1`: a fixed Whitespace artifact,
- `I2`: a fixed FALSE artifact,
- `p`: a variable FRACTRAN program.

The corresponding semantic equation is:

```text
[[I1]]_Whitespace( encode1(I2, encode2(p, input)) ) = [[p]]_FRACTRAN(input)
```

In the current implementation, `I1` is executed from raw Whitespace concrete syntax, `I2` is supplied as raw FALSE source that the Whitespace layer lexes and interprets itself, and the bottom FRACTRAN program is supplied as raw `.frac` text that the FALSE layer parses itself.

The executable prototype lives in:

- [ws_false_fractran_chain/chain.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/chain.py)
- [ws_false_fractran_chain/source_langs.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/source_langs.py)
- [ws_false_fractran_chain/false_vm.ws](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.ws)
- [ws_false_fractran_chain/false_vm.wsasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.wsasm)
- [ws_false_fractran_chain/build_raw_whitespace_vm.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/build_raw_whitespace_vm.py)
- [ws_false_fractran_chain/fractran_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_vm.false)
- [ws_false_fractran_chain/fractran_trace_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_trace_vm.false)
- [ws_false_fractran_chain/programs](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs)

## 2. Why These Three

### Whitespace

Whitespace is a classic esolang whose surface syntax is made only of spaces, tabs, and newlines.

The runtime artifact is now [false_vm.ws](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.ws), a concrete Whitespace file containing only whitespace characters. For maintainability, it is generated from [false_vm.wsasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.wsasm) by [build_raw_whitespace_vm.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/build_raw_whitespace_vm.py).

### FALSE

FALSE is a tiny, stack-based esolang with a strongly concatenative style. It is a good middle layer because it is expressive enough to host an interpreter, but still compact enough to support a bounded source-faithful subset inside the Whitespace layer.

The fixed interpreter artifacts are now raw FALSE source files:

- [fractran_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_vm.false)
- [fractran_trace_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_trace_vm.false)

They use ordinary FALSE surface forms such as variables with `:` and `;`, lambdas `[ ... ]`, conditionals `?`, loops `#`, stack operators, and arithmetic.

### FRACTRAN

FRACTRAN is a radically different kind of esolang: an ordered list of fractions. Computation is just repeated multiplication by the first fraction that yields an integer.

This makes it a strong bottom layer because its semantics are simple, mathematically distinctive, and very different from stack machines.

## 3. Prototype Structure

### Stage 1: Python hosts Whitespace

[chain.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/chain.py) implements:

- a concrete Whitespace interpreter,
- a raw FALSE parser/compiler used for direct verification,
- a direct FALSE VM executor,
- a direct FRACTRAN interpreter for verification.

Python is the external host only. It is not one of the three chain languages.

### Stage 2: Whitespace hosts FALSE

[false_vm.ws](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.ws) is a fixed Whitespace program. Operationally, it interprets raw FALSE source characters supplied through:

- `false_src`
- `f_locals`
- `f_stack`
- `call_ret`
- `call_end`
- `call_mode`
- `call_cond`
- `call_body`

The Whitespace level now performs its own source-driven FALSE execution for a bounded subset of FALSE. In practice, it handles:

- whitespace skipping,
- `0` and `1`,
- variables with `:` and `;`,
- block literals `[ ... ]`,
- conditionals `?`,
- loops `#`,
- `.` and `\\`,
- `+ - * / > = &`,
- the FRACTRAN intrinsics `l;!`, `n;!`, and `d;!`.

It also gives the FALSE level access to raw FRACTRAN source through:

- `frac_src`
- the intrinsics `p;!` for source length and `c;!` for source-character access

### Stage 3: FALSE hosts FRACTRAN

[fractran_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_vm.false) is a fixed FALSE program that parses raw `.frac` text and then implements the halting FRACTRAN semantics:

1. scan the fraction list left to right,
2. find the first denominator dividing the current integer,
3. apply the fraction,
4. restart the scan,
5. halt when no fraction applies.

For nonterminating workloads such as the prime generator, the prototype also includes a second fixed FALSE VM:

- [fractran_trace_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_trace_vm.false)

This trace VM:

- emits the initial FRACTRAN integer,
- emits each subsequent integer after one FRACTRAN step,
- stops after a fixed step budget or when the program halts naturally.

That makes nonterminating FRACTRAN programs testable and comparable against an external oracle.

### Stage 4: FRACTRAN programs are runtime data

The current sample FRACTRAN programs are:

- [strip_twos.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/strip_twos.frac)
- [halve_then_triple.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/halve_then_triple.frac)
- [quarter_then_five.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/quarter_then_five.frac)
- [multiply.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/multiply.frac)
- [prime_generator.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/prime_generator.frac)

Only this bottom layer varies per workload.

The multiplication program is the first genuinely nontrivial workload in this chain:

- input is encoded as `2^a * 3^b`
- output is `5^(a*b)`

So, for example:

```text
a = 3, b = 2
input  = 2^3 * 3^2 = 72
output = 5^6       = 15625
```

The prime generator is more ambitious still. It is Conway's classical nonterminating FRACTRAN prime generator:

- start from `n = 2`
- run for a bounded number of FRACTRAN steps
- inspect the trace
- whenever a term is a pure power of `2`, its exponent is prime

Through the full chain, the first five extracted primes are:

```text
2 3 5 7 11
```

## 4. How Execution Works

For:

```sh
python3 ws_false_fractran_chain/chain.py run halve_then_triple 14
```

the execution path is:

1. Python interprets the fixed Whitespace file [false_vm.ws](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.ws)
2. the fixed FALSE file [fractran_vm.false](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/fractran_vm.false) is supplied as raw source to that Whitespace VM
3. that FALSE program interprets the FRACTRAN program [halve_then_triple.frac](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/programs/halve_then_triple.frac)
4. the FRACTRAN result is emitted as output

For input `14`, the bottom semantics are:

```text
14 -> 21
```

and the full chain preserves that result.

## 5. Relation to the Formal Framework

This prototype is again a **strongly pure interpreter chain** within the normalized execution model, and it is now more source-faithful at the top two semantic levels:

- the Whitespace interpreter artifact is fixed,
- the FALSE interpreter artifact is fixed,
- the FRACTRAN program is runtime data,
- the user input integer is runtime data.

So under the framework:

- the chain is **logic-generic**,
- **artifact-fixed**,
- **runtime-fed**.

That makes it structurally analogous to the "pure triple chain" idea in the ArnoldC repository, but with a different remaining impurity profile: the tower is now raw-source-faithful across all three esolang layers, while the outer Python host and the bounded FALSE subset remain pragmatic engineering constraints.

## 6. Running It

Verify all sample programs:

```sh
python3 ws_false_fractran_chain/chain.py verify
```

Run a FRACTRAN program through the full chain:

```sh
python3 ws_false_fractran_chain/chain.py run strip_twos 40
python3 ws_false_fractran_chain/chain.py run halve_then_triple 14
python3 ws_false_fractran_chain/chain.py run quarter_then_five 28
python3 ws_false_fractran_chain/chain.py multiply 3 2
python3 ws_false_fractran_chain/chain.py prime-demo 5
```

Run FRACTRAN directly:

```sh
python3 ws_false_fractran_chain/chain.py direct strip_twos 40
```

Run the external-oracle comparison:

```sh
python3 ws_false_fractran_chain/chain.py oracle-verify
python3 ws_false_fractran_chain/chain.py multiply-oracle 3 2
python3 ws_false_fractran_chain/chain.py trace-oracle prime_generator 2 4000
python3 ws_false_fractran_chain/test_with_rfractran.py
```

After the raw `.frac` parser upgrade, the full chain has been revalidated on:

- `strip_twos(40) -> 5`
- `halve_then_triple(14) -> 21`
- `quarter_then_five(28) -> 35`
- `multiply(72) -> 15625 = 5^6`
- `multiply(432) -> 244140625 = 5^12`
- `prime_generator(2)` trace-prefix agreement with Python FRACTRAN and `Rfractran` for 4000 steps
- compiled `power_of_two` and `fibonacci` workloads through the register-machine compiler

The practical path is now restored under a validated fast host: Python checks that [false_vm.wsasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.wsasm) compiles exactly to [false_vm.ws](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/false_vm.ws), then executes a compiled wsasm runtime with pre-seeded FALSE token and block caches. The main fixes were semantic: correcting raw FALSE conditional operand order and correcting the cached FALSE `&` handler so it matches the uncached logical-AND behavior.

## 7. Cross-Interpreter Oracle

FRACTRAN does not appear to have a canonical "official interpreter" distributed by Conway or a standards body. The practical substitute here is the CRAN package **Rfractran**, which is explicitly an external FRACTRAN interpreter.

The cross-interpreter test in [test_with_rfractran.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/test_with_rfractran.py) compares four views of the same workload:

1. direct FRACTRAN execution in Python,
2. external FRACTRAN execution via `Rfractran`,
3. the fixed raw FALSE FRACTRAN interpreter,
4. the full Whitespace -> FALSE -> FRACTRAN chain.

For terminating FRACTRAN programs, the test checks:

- Python trace = Rfractran trace
- raw FALSE interpreter final result = final FRACTRAN value
- full chain final result = final FRACTRAN value

For Conway's nonterminating prime generator, the test checks a bounded trace prefix:

- Python FRACTRAN prefix = Rfractran prefix
- raw FALSE trace VM prefix = Python prefix
- full Whitespace -> FALSE -> FRACTRAN trace prefix = Python prefix

and then extracts powers of `2` from that chain-produced trace to recover the first primes.

This gives a much stronger claim than "the chain seems to work on a few examples": it is cross-checked against an independent external implementation on both terminating and nonterminating FRACTRAN workloads.

On top of the handwritten FRACTRAN programs, the repository now also includes a small **register-machine to FRACTRAN compiler**:

- [FRACTRAN_REGISTER_MACHINE_COMPILER.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/FRACTRAN_REGISTER_MACHINE_COMPILER.md)
- [register_machine.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/register_machine.py)
- [power_of_two.mrm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/machines/power_of_two.mrm)
- [fibonacci.mrm](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain/machines/fibonacci.mrm)

The sample machines now cover two different control-flow patterns:

- `power_of_two`: nested-loop doubling, producing `2^n`
- `fibonacci`: state rotation and accumulation, producing `(F_n, F_(n+1))`

Each machine is verified across:

1. direct register-machine semantics,
2. compiled FRACTRAN semantics,
3. external `Rfractran`,
4. the full Whitespace -> FALSE -> FRACTRAN chain.

For example:

```sh
python3 ws_false_fractran_chain/register_machine.py verify power_of_two 5 0 0
python3 ws_false_fractran_chain/register_machine.py verify power_of_two 6 0 0
python3 ws_false_fractran_chain/register_machine.py verify fibonacci 7 0 0 0 0 0
python3 ws_false_fractran_chain/register_machine.py verify fibonacci 8 0 0 0 0 0
```

which yields:

- `(5,0,0) -> (0,32,0)`
- `(6,0,0) -> (0,64,0)`
- `(7,0,0,0,0,0) -> (0,13,21,0,0,0)`
- `(8,0,0,0,0,0) -> (0,21,34,0,0,0)`

## 8. Why This Trio Is Interesting

This trio is stronger conceptually than choosing three close relatives of Brainfuck.

It spans:

- a control-and-heap stack machine,
- a concatenative stack language,
- an arithmetic rewriting system.

So it tests the framework against **heterogeneous** esoteric computation models, not just syntactic variants of the same underlying machine.

That is the main point:

> the framework is robust across esolangs with very different semantics, provided each stage exposes a bounded executable representation to the next one.

## 9. Limits

This is still a bounded executable subset, not a full implementation of all three raw surface languages:

- the checked-in Whitespace runtime artifact is real whitespace, but it is generated from a readable `.wsasm` source for maintainability,
- the Whitespace layer implements a bounded raw FALSE subset rather than the whole FALSE language,
- the FRACTRAN programs are still passed as integer arrays rather than parsed from raw `.frac` text inside FALSE.

Those are deliberate choices. The purpose is to make the **interpreter chain** concrete and testable.

## 10. Summary

For `N = 3`, a good esolang instantiation distinct from MnM, Brainfuck, and ArnoldC is:

```text
Whitespace -> FALSE -> FRACTRAN
```

The prototype in [ws_false_fractran_chain](/Users/mathieuacher/SANDBOX/quine-N-proglang/ws_false_fractran_chain) now executes exactly that pattern.
