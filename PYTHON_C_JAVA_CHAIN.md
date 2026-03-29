# Python -> C -> Java: A Practical N=3 Instantiation

This document instantiates the framework in [INTERPRETER_CHAIN_FORMALIZATION.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/INTERPRETER_CHAIN_FORMALIZATION.md) for `N = 3`, using language families shaped like Python, C, and Java.

The key design choice is pragmatic:

- **full Python, full C, and full Java are too large** to fully model in one small prototype,
- so the executable prototype uses **bounded, runnable subsets**:
  - `Python` as the real top-level implementation language,
  - `MiniC` as a C-shaped imperative subset,
  - `MiniJava` as a Java-shaped stack-bytecode subset.

This keeps the semantic structure of the chain intact while making the prototype small enough to run and inspect.

## 1. The Instantiation

We instantiate the formal chain as:

```text
L0 = Python
L1 = MiniC          (C-shaped source subset)
L2 = MiniJava       (Java-shaped stack bytecode subset)
```

with:

- `I1`: a **fixed Python interpreter** for `MiniC`,
- `I2`: a **fixed MiniC interpreter** for `MiniJava`,
- `p`: a variable `MiniJava` program.

The chain equation becomes:

```text
[[I1]]_Python( encode1(I2, encode2(p, input)) ) = [[p]]_MiniJava(input)
```

Concretely in this repository:

- `I1` is implemented in [py_c_java_chain/chain.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/py_c_java_chain/chain.py)
- `I2` is the fixed MiniC source file [py_c_java_chain/minijava_vm.mc](/Users/mathieuacher/SANDBOX/quine-N-proglang/py_c_java_chain/minijava_vm.mc)
- `p` is any MiniJava assembly program in [py_c_java_chain/programs](/Users/mathieuacher/SANDBOX/quine-N-proglang/py_c_java_chain/programs)

## 2. Why This Counts as "Python -> C -> Java"

This is not a marketing trick. It is a standard way to make general-language towers executable:

- the **top language is real Python**,
- the **middle language is C-like source**, with C-style variables, assignment, `if`, `while`, and side-effecting builtins,
- the **bottom language is Java-like bytecode**, which is a much better semantic target than raw Java source for an interpreter chain.

For real systems, the practical object to interpret for Java is usually **JVM bytecode**, not arbitrary Java source text.

Likewise, the practical object to interpret for C is often:

- a restricted C subset,
- an AST,
- or an IR such as a typed control-flow graph.

So this prototype mirrors how a real general-purpose chain would be engineered: **surface languages are normalized into machine-friendly intermediate forms**.

## 3. The Prototype Architecture

### Stage 1: Python hosts a generic MiniC interpreter

[py_c_java_chain/chain.py](/Users/mathieuacher/SANDBOX/quine-N-proglang/py_c_java_chain/chain.py) provides:

- a tokenizer and parser for `MiniC`,
- an evaluator for MiniC expressions and statements,
- builtins such as `get`, `set`, `push`, `pop`, and `read_int`.

This is the fixed stage `I1`.

### Stage 2: MiniC hosts a generic MiniJava interpreter

[py_c_java_chain/minijava_vm.mc](/Users/mathieuacher/SANDBOX/quine-N-proglang/py_c_java_chain/minijava_vm.mc) is a fixed MiniC program that interprets a stack VM with opcodes:

- `halt`
- `iconst`
- `iload`
- `istore`
- `iadd`
- `isub`
- `imul`
- `idiv`
- `print`
- `goto`
- `if_icmpgt`
- `if_icmple`
- `read_int`

This is the fixed stage `I2`.

### Stage 3: MiniJava programs are runtime data

The bottom programs vary:

- [sum_to_n.mjasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/py_c_java_chain/programs/sum_to_n.mjasm)
- [factorial.mjasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/py_c_java_chain/programs/factorial.mjasm)
- [double_input.mjasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/py_c_java_chain/programs/double_input.mjasm)

The Python runner assembles these into opcode and operand arrays, then feeds them to the fixed MiniC interpreter.

## 4. How It Works in Practice

Execution proceeds in three steps:

1. Python parses and interprets the fixed MiniC file `minijava_vm.mc`.
2. That MiniC program reads:
   - `program_ops`
   - `program_args`
   - `inputs`
3. The MiniC program then executes the MiniJava bytecode program and emits outputs.

The important point is that the upper artifacts stay fixed:

- the Python interpreter does not change per workload,
- the MiniC Java interpreter does not change per workload,
- only the MiniJava program and its inputs change.

This makes the prototype a genuine **generic interpreter chain**, not a compile-time specialization pipeline.

## 5. Classification Under the Formal Framework

Using the terminology from [INTERPRETER_CHAIN_FORMALIZATION.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/INTERPRETER_CHAIN_FORMALIZATION.md):

- `I1` is **logic-generic**
- `I1` is **artifact-fixed**
- `I1` is **runtime-fed**

- `I2` is **logic-generic**
- `I2` is **artifact-fixed**
- `I2` is **runtime-fed**

So this prototype is a **strongly pure chain** in the same sense as the ArnoldC Path 6 construction, just at a smaller and more practical scale.

## 6. Running the Prototype

Verify the direct MiniJava semantics against the full chain:

```sh
python3 py_c_java_chain/chain.py verify
```

Run a program through the full chain:

```sh
python3 py_c_java_chain/chain.py run sum_to_n 10
python3 py_c_java_chain/chain.py run factorial 6
python3 py_c_java_chain/chain.py run double_input 21
```

Run the same program directly in Python for comparison:

```sh
python3 py_c_java_chain/chain.py direct sum_to_n 10
```

Expected outputs:

- `sum_to_n 10 -> 55`
- `factorial 6 -> 720`
- `double_input 21 -> 42`

## 7. What This Demonstrates

This prototype demonstrates that the general framework is not limited to esolangs.

It works for general-purpose language families if you choose the right semantic boundary:

- do not interpret full C text if a C-like IR is enough,
- do not interpret full Java source if bytecode is the stable executable object,
- keep the chain centered on **machine models**, not on parser completeness.

That is the practical lesson:

> general-purpose interpreter chains are tractable when each stage is expressed as a bounded executable subset or IR.

## 8. How to Push This Toward "Real" C and Java

The next realistic upgrades would be:

### Option A: Python -> C AST -> JVM bytecode

- Replace `MiniC` with a larger C subset or a normalized AST.
- Keep the Python top interpreter.
- Replace `MiniJava` assembly with a larger JVM-like bytecode.

This is the cleanest path if the goal is research on semantic towers.

### Option B: Python -> C IR -> Java classfile subset

- Parse C into an IR instead of source-level statements.
- Compile Java source with `javac`.
- Interpret a restricted `.class` model rather than hand-written assembly.

This is closer to actual toolchains.

### Option C: Multi-stage specialization

If the generic chain is too slow, introduce the Path-2 style move:

- specialize the C interpreter with respect to one Java program,
- or specialize the Python interpreter with respect to one C interpreter.

That produces residual artifacts and moves the design toward partial evaluation / Futamura projections.

## 9. Limits of This Prototype

This prototype intentionally does **not** model:

- pointers,
- heap allocation,
- structs,
- function calls in C,
- objects,
- methods,
- exceptions,
- inheritance,
- threads,
- real JVM class loading.

Those are omitted because the point here is not completeness. The point is to make the **interpreter-chain structure** executable and inspectable.

## 10. Summary

For `N = 3`, a practical general-purpose instantiation is:

```text
Python interpreter
  -> fixed C-like interpreter
    -> variable Java-like bytecode program
```

This preserves the theoretical shape of the framework while using the right engineering compromise: bounded subsets at each layer, fixed interpreters above, variable programs below.
