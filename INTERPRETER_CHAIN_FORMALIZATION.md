# N-Language Interpreter Chains

This note formalizes the construction exemplified by [`acherm/agentic-arnoldc`](https://github.com/acherm/agentic-arnoldc), especially its ArnoldC -> MnM -> Brainfuck tower and the repository's "pure triple chain" design.

The repository is most usefully understood as an **interpreter-chain** project, not as a quine project:

- `Path 2` is a doubly specialized chain: BF is specialized into MnM, then MnM is specialized into ArnoldC.
- `Path 4` is a mixed chain: ArnoldC is a generic MnM interpreter, but the MnM layer is still specialized to one BF program.
- `Path 6` is the strong form: one fixed ArnoldC interpreter runs one fixed MnM interpreter, which runs any BF program and BF input supplied at runtime.

At the time of inspection, the repository's `main` branch head was `d0e7262`, and the README describes `Path 6` as a fixed 290,571-line ArnoldC interpreter running a fixed 4,654-instruction MnM BF interpreter, with runtime support for any BF program and BF input within fixed bounds (120 BF instructions, 20 tape cells).

## 1. Core Idea

Let `L0, L1, ..., LN` be programming languages.

- `L0` is the outermost executable language.
- `LN` is the user-facing target language.
- For each `i` in `1..N`, an artifact written in `L(i-1)` realizes the semantics of `Li`.

The goal is not source reproduction. The goal is **semantic preservation through a stack of interpreters**:

> running the top artifact in `L0` on an encoded payload should produce the same observable result as directly running the bottom program in `LN`.

For the ArnoldC example:

- `L0 = ArnoldC` as compiled to JVM bytecode,
- `L1 = MnM`,
- `L2 = Brainfuck`.

The "pure" construction achieves:

```text
run_ArnoldC(fixed_MnM_interpreter, encode_MnM(fixed_BF_interpreter, encode_BF(program, input)))
=
run_BF(program, input)
```

modulo fixed resource bounds.

## 2. Formal Model

### 2.1 Languages and Semantics

For each language `Li`, let:

- `Prog_i` be the set of programs of `Li`,
- `In_i` be the admissible input space,
- `Out` be a shared observational output domain,
- `[[p]]_i : In_i -> Out` be the semantics of program `p in Prog_i`.

We only require extensional semantics here: same output means same behavior for the purposes of the chain.

### 2.2 A Generic Interpreter Stage

A **generic interpreter stage** from `Li` into `L(i-1)` is a pair `(I_i, enc_i)` such that:

- `I_i in Prog_(i-1)` is fixed,
- `enc_i : Prog_i x In_i -> In_(i-1)` encodes an `Li` program and its input as data consumable by `I_i`,
- for every supported `(p, x)`:

```text
[[I_i]]_(i-1)(enc_i(p, x)) = [[p]]_i(x)
```

This is the cleanest notion of a stage. The interpreter is fixed once and for all; only data changes.

### 2.3 A Specialized Stage

A **specialized stage** from `Li` into `L(i-1)` is a generator `G_i` such that:

- `G_i : Prog_i -> Prog_(i-1)`,
- for every supported `p in Prog_i` and input `x`:

```text
[[G_i(p)]]_(i-1)(x) = [[p]]_i(x)
```

This is not a generic interpreter anymore. It is a residual program in the upper language, specialized to one lower-language program.

This is exactly how `generate_mnm_interpreter.py` behaves for MnM and how `generate_mnm_bf.py` behaves for BF-to-MnM: the runtime artifact changes with the payload program.

### 2.4 Mixed N-Stage Chains

An **N-stage interpreter chain** is a sequence:

```text
C = (L0, L1, ..., LN; S1, S2, ..., SN)
```

where each `S_i` is either:

- a generic stage `(I_i, enc_i)`, or
- a specialized stage `G_i`.

The chain is evaluated recursively from the bottom language upward.

If all stages are generic, define:

```text
payload_N(p, x) = enc_N(p, x)
payload_i(p_i, x_i) = enc_i(p_i, payload_(i+1))
```

and the overall correctness condition is:

```text
[[I_1]]_0(payload_1(I_2, ..., I_N, p, x)) = [[p]]_N(x)
```

More intuitively: the top stage receives the next interpreter as program-data, plus the remainder of the tower as its input-data, until the final payload is the target program and user input.

If some stages are specialized, replace the corresponding generic interpreter by its residual artifact.

## 3. Strong Purity

The ArnoldC repository motivates a stronger notion than "generic interpreter."

A chain can be classified along three independent axes:

### 3.1 Logic-Generic

A stage is **logic-generic** if its control logic is independent of the lower-level payload program.

- Example: `build_mnm_vm.py` generates ArnoldC code whose dispatch logic is the same for every MnM program.
- Counterexample: `generate_mnm_interpreter.py` emits different ArnoldC control flow depending on the MnM program.

### 3.2 Artifact-Fixed

A stage is **artifact-fixed** if the exact emitted source artifact is identical across workloads.

- A generated family of VMs with different capacities is logic-generic but not artifact-fixed.
- Path 6 is artifact-fixed at both levels.

### 3.3 Runtime-Fed

A stage is **runtime-fed** if the lower-language program and dynamic input arrive only at runtime as data.

- Path 2 is not runtime-fed: the BF program is baked into generated artifacts.
- Path 6 is runtime-fed end-to-end: BF code and BF input arrive via the MnM input queue at runtime.

### 3.4 Strongly Pure Chains

Call a chain **strongly pure** if every stage is:

- logic-generic,
- artifact-fixed,
- runtime-fed.

Under this definition:

- `Path 2` is not pure.
- `Path 4` is only partially pure.
- `Path 6` is the strong form and deserves the "holy grail" label used in the repo.

## 4. The Problem Being Solved

The general problem solved by the repository can be stated as follows.

### Problem: Deep Semantic Embedding Under Severe Host Constraints

Given languages `L0, ..., LN` and a target `LN` program `p`,

construct artifacts in `L0, ..., L(N-1)` such that:

```text
top_run(p, x) = [[p]]_N(x)
```

while maximizing some combination of:

- interpreter genericity,
- artifact stability,
- runtime configurability,
- supported program size,
- supported input expressiveness,
- performance.

subject to hard representational limits in the host languages.

In `agentic-arnoldc`, the main constraints are unusually brutal:

- ArnoldC has no arrays,
- ArnoldC has minimal I/O,
- ArnoldC originally had compiler limits around locals and methods,
- the JVM constant pool imposes a hard upper bound on Path 6's generic fixed-size design.

The central technical move is therefore:

> replace dynamic data structures by finite, addressable slots plus explicit `read`, `write`, and `fetch` dispatch chains.

That move appears repeatedly:

- BF tape becomes individual MnM or ArnoldC variables,
- MnM program storage becomes indexed slots,
- queues and stacks become fixed banks of variables,
- random access becomes linear equality-dispatch.

This is why the same architecture generalizes well to other small abstract machines.

## 5. A General Recipe for N Languages

To generalize beyond ArnoldC -> MnM -> BF, define for each stage `Li <- L(i+1)`:

### 5.1 An Abstract Machine for `L(i+1)`

Choose a small-step machine:

- control state,
- program store,
- data store,
- input state,
- output action,
- transition relation.

This matters more than surface syntax. The easiest languages to chain are those that can be reduced to:

- numeric opcodes,
- finite control,
- finite collections of mutable cells,
- explicit instruction pointers and stacks.

### 5.2 A Data Representation in `Li`

Encode each lower-level structure into something the upper language can manipulate:

- arrays -> numbered slots,
- strings -> integer streams or symbol tables,
- labels -> instruction indices,
- input -> queues,
- heaps/stacks -> banks of cells plus read/write helpers.

### 5.3 A Stage Interface

For each stage, implement at least:

- `fetch`,
- `read`,
- `write`,
- `step`,
- `load input`,
- `emit output`.

These need not be named literally that way, but the decomposition is stable across languages.

### 5.4 A Staging Policy

Choose one of:

- generic interpreter,
- specialized residualizer,
- mixed pipeline.

This decision dominates both purity and performance.

### 5.5 A Capacity Vector

For each generic fixed artifact, define bounds:

- program length,
- tape/heap size,
- stack size,
- call depth,
- input-queue length,
- string-table size.

The supported domain of the chain is then not all programs of `LN`, but a bounded subset `D_N(B)`.

That is exactly how Path 6 should be stated formally:

```text
Path6 is correct for all BF programs p and BF inputs x such that
  len(p) <= 120
  max_tape_cells(p, x) <= 20
```

within the repo's chosen fixed MnM/ArnoldC capacities.

## 6. Classification of the ArnoldC Repository

The repo contains three conceptually different families.

| Path | What happens | Formal type |
|---|---|---|
| 2 | BF specialized into MnM, then MnM specialized into ArnoldC | Two-stage residualization / compilation chain |
| 4 | Fixed ArnoldC MnM interpreter runs a BF-specialized MnM interpreter | Mixed chain: generic over MnM, specialized over BF |
| 6 | Fixed ArnoldC MnM interpreter runs fixed generic MnM BF interpreter | Strongly pure interpreter chain |

This is why Path 6 is the most interesting result.

It is not just "three languages deep." It is the first point at which the construction becomes a reusable **N-language pattern**:

- every stage is an interpreter artifact,
- lower-layer code is treated as runtime data,
- target programs vary without regenerating upper-layer artifacts,
- the only remaining variability is the bounded input payload.

## 7. Relation to Quines

### 7.1 What a Quine Preserves

A quine preserves **source identity**:

```text
run(p) = source(p)
```

A quine relay preserves source identity across a cycle of languages:

```text
run(p_i) = source(p_(i+1))
run(p_N) = source(p_1)
```

Its invariant is syntactic reproduction.

### 7.2 What an Interpreter Chain Preserves

An interpreter chain preserves **program behavior**:

```text
top_run(p, x) = direct_run(p, x)
```

Its invariant is semantic equivalence, not source reproduction.

### 7.3 Why the ArnoldC Work Is Not a Quine

The ArnoldC tower does not reproduce its own source, nor the next stage's source, as its main objective.

Instead, it:

- consumes lower-level programs as data,
- interprets them,
- preserves the target program's observable behavior.

So the closest category is:

- interpreter tower,
- semantic relay,
- staged cross-language execution pipeline.

It is adjacent to quine relays because both require careful cross-language representation, but the preserved object is different.

### 7.4 The Right Comparison

Quine relay literature asks:

> can source text survive passage through many languages and return to itself?

This repository asks:

> can semantics survive passage through many languages, even when each language lacks the data structures needed to host the next one naturally?

That makes it closer in spirit to:

- interpreter towers,
- bootstrapping and virtual machines,
- staged compilation,
- Futamura-style specialization.

In fact, Path 2 is best viewed as quine-adjacent only superficially. Semantically it is much closer to a hand-built first Futamura projection:

- specialize the MnM interpreter with respect to one MnM program,
- then specialize the MnM-level BF interpreter with respect to one BF program,
- obtain a residual ArnoldC program that directly realizes the bottom computation.

### 7.5 Intersection With Quines

The two worlds do intersect.

If the bottom program `p in LN` is itself a quine or a relay stage, then the chain executes a quine through interpreters. But that does not make the chain itself a quine.

A useful distinction is:

- **source relay**: the transported object is program text,
- **semantic relay**: the transported object is program meaning.

The ArnoldC project belongs in the second class.

## 8. Suggested Terminology for the Generalized Research Problem

If you want to generalize this line of work beyond BF and MnM, the cleanest terminology is something like:

- **N-language interpreter chain**
- **cross-language interpreter tower**
- **semantic relay across N languages**
- **strongly pure interpreter tower** for the Path 6 style

I would avoid calling the construction a quine unless a fixed-point source-reproduction claim is explicitly part of the artifact.

## 9. Practical Generalization Criteria

The approach should generalize well to languages that satisfy most of the following:

- small instruction set or easy reduction to bytecode/opcodes,
- integer-centric semantics,
- explicit control flow,
- bounded or preallocatable memory model,
- no hard dependence on first-class strings or dynamic heap graphs,
- no reliance on complex runtime objects that are hard to reify in the host.

Good candidates:

- tiny stack machines,
- register machines,
- bytecode VMs,
- Forth-like or BF-like languages,
- small educational languages with explicit AST/bytecode.

Hard candidates:

- languages with closures and heap-allocated environments,
- object systems with dynamic dispatch,
- heavy string processing,
- reflection,
- concurrency,
- exceptions with non-local unwinding,
- GC-sensitive semantics.

Those are not impossible, but they change the problem from "slot-and-dispatch simulation" into "runtime reconstruction."

## 10. One-Sentence Summary

The main contribution of the ArnoldC -> MnM -> BF work is not a cross-language quine relay, but a bounded, strongly pure interpreter tower that preserves **behavior** across multiple languages under extreme representational constraints; Path 6 is the reusable N-language pattern.

## Sources

- [agentic-arnoldc repository](https://github.com/acherm/agentic-arnoldc)
- [Repository README](https://github.com/acherm/agentic-arnoldc/blob/main/README.md)
- [Generic ArnoldC MnM interpreter generator](https://github.com/acherm/agentic-arnoldc/blob/main/build_mnm_vm.py)
- [Generic MnM BF interpreter generator](https://github.com/acherm/agentic-arnoldc/blob/main/build_mnm_bf_generic.py)
- [MnM-to-ArnoldC specialized generator](https://github.com/acherm/agentic-arnoldc/blob/main/generate_mnm_interpreter.py)
- [BF-to-MnM specialized generator](https://github.com/acherm/agentic-arnoldc/blob/main/generate_mnm_bf.py)
