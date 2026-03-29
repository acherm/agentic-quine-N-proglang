# JavaScript -> Ruby -> Lua -> Perl: A Practical N=4 Instantiation

This document extends the framework in [INTERPRETER_CHAIN_FORMALIZATION.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/INTERPRETER_CHAIN_FORMALIZATION.md) from `N = 3` to `N = 4`, using four language families different from Python, C, and Java.

The executable prototype uses:

- real **JavaScript** at the top,
- a fixed **MiniRuby** source interpreter,
- a fixed **MiniLua** bytecode interpreter,
- variable **MiniPerl** bytecode programs.

So the practical chain is:

```text
JavaScript -> MiniRuby -> MiniLua -> MiniPerl
```

As before, the key engineering move is to cut the chain at **semantic boundaries that are executable**:

- Ruby is represented as a small source subset,
- Lua is represented as a small register-bytecode VM,
- Perl is represented as a small stack-bytecode VM.

This keeps the chain runnable while preserving the theoretical structure.

## 1. Instantiation of the Framework

We instantiate the levels as:

```text
L0 = JavaScript
L1 = MiniRuby
L2 = MiniLua
L3 = MiniPerl
```

with:

- `I1`: a fixed JavaScript interpreter for MiniRuby,
- `I2`: a fixed MiniRuby interpreter for MiniLua bytecode,
- `I3`: a fixed MiniLua interpreter for MiniPerl bytecode,
- `p`: a variable MiniPerl program.

The chain equation is:

```text
[[I1]]_JS( encode1(I2, encode2(I3, encode3(p, input))) ) = [[p]]_MiniPerl(input)
```

In repository terms:

- `I1` lives in [js_ruby_lua_perl_chain/chain.js](/Users/mathieuacher/SANDBOX/quine-N-proglang/js_ruby_lua_perl_chain/chain.js)
- `I2` is [js_ruby_lua_perl_chain/lua_vm.rbmini](/Users/mathieuacher/SANDBOX/quine-N-proglang/js_ruby_lua_perl_chain/lua_vm.rbmini)
- `I3` is [js_ruby_lua_perl_chain/perl_vm.luasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/js_ruby_lua_perl_chain/perl_vm.luasm)
- `p` is any MiniPerl program in [js_ruby_lua_perl_chain/programs](/Users/mathieuacher/SANDBOX/quine-N-proglang/js_ruby_lua_perl_chain/programs)

## 2. Why This Counts as a Real N=4 Attempt

This is not four arbitrary names pasted onto one VM. Each layer has a different role and representation:

- **JavaScript** is the real host language and implements the top evaluator.
- **MiniRuby** is a source language with Ruby-style assignment, `while ... do ... end`, and `if ... then ... else ... end`.
- **MiniLua** is a register VM with explicit `loadk`, `move`, `getarr`, `setarr`, `jz`, and `readint` instructions.
- **MiniPerl** is a stack VM with `const`, `load`, `store`, `add`, `mul`, `goto`, `if_gt`, and `read_int`.

So the prototype does not just add a fourth label. It adds a fourth semantic layer with its own machine model.

## 3. The Prototype Layout

### Stage 1: JavaScript hosts MiniRuby

[chain.js](/Users/mathieuacher/SANDBOX/quine-N-proglang/js_ruby_lua_perl_chain/chain.js) contains:

- a tokenizer and parser for MiniRuby,
- an evaluator for MiniRuby statements and expressions,
- assemblers for MiniLua and MiniPerl programs,
- a direct MiniPerl interpreter for verification.

This is the fixed `I1`.

### Stage 2: MiniRuby hosts MiniLua

[lua_vm.rbmini](/Users/mathieuacher/SANDBOX/quine-N-proglang/js_ruby_lua_perl_chain/lua_vm.rbmini) is a fixed MiniRuby program that interprets the MiniLua register VM.

Its job is to:

- fetch MiniLua opcodes and operands,
- update the MiniLua register bank,
- manipulate the MiniLua array bank,
- forward `print` and `read_int` to the outer host.

This is the fixed `I2`.

### Stage 3: MiniLua hosts MiniPerl

[perl_vm.luasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/js_ruby_lua_perl_chain/perl_vm.luasm) is a fixed MiniLua assembly program that interprets MiniPerl bytecode.

Its job is to:

- fetch `perl_ops[ip]` and `perl_args[ip]`,
- maintain MiniPerl locals and stack,
- implement MiniPerl control flow and arithmetic,
- emit final outputs.

This is the fixed `I3`.

### Stage 4: MiniPerl programs vary at runtime

The current sample programs are:

- [sum_to_n.plasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/js_ruby_lua_perl_chain/programs/sum_to_n.plasm)
- [factorial.plasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/js_ruby_lua_perl_chain/programs/factorial.plasm)
- [triple.plasm](/Users/mathieuacher/SANDBOX/quine-N-proglang/js_ruby_lua_perl_chain/programs/triple.plasm)

Only this bottom layer changes per workload.

## 4. How the End-to-End Run Works

For a command such as:

```sh
node js_ruby_lua_perl_chain/chain.js run factorial 6
```

execution proceeds as follows:

1. JavaScript parses and interprets the fixed MiniRuby file `lua_vm.rbmini`.
2. That MiniRuby program interprets the fixed MiniLua program `perl_vm.luasm`.
3. That MiniLua program interprets the variable MiniPerl program `factorial.plasm`.
4. The MiniPerl program reads the input `6` and outputs `720`.

This is a genuine four-layer semantic chain:

```text
JS host
  -> Ruby-family interpreter
    -> Lua-family interpreter
      -> Perl-family program
```

## 5. Purity Classification

Using the terminology from [INTERPRETER_CHAIN_FORMALIZATION.md](/Users/mathieuacher/SANDBOX/quine-N-proglang/INTERPRETER_CHAIN_FORMALIZATION.md):

- `I1` is logic-generic, artifact-fixed, runtime-fed
- `I2` is logic-generic, artifact-fixed, runtime-fed
- `I3` is logic-generic, artifact-fixed, runtime-fed

So this prototype is again a **strongly pure interpreter chain**.

That matters because it means:

- upper artifacts stay fixed,
- lower programs are data,
- no regeneration is needed when the bottom program changes.

## 6. Running the Prototype

Verify the whole chain against direct MiniPerl execution:

```sh
node js_ruby_lua_perl_chain/chain.js verify
```

Run a program through the full chain:

```sh
node js_ruby_lua_perl_chain/chain.js run sum_to_n 10
node js_ruby_lua_perl_chain/chain.js run factorial 6
node js_ruby_lua_perl_chain/chain.js run triple 14
```

Run the bottom language directly for comparison:

```sh
node js_ruby_lua_perl_chain/chain.js direct sum_to_n 10
```

Verified sample outputs:

- `sum_to_n 10 -> 55`
- `factorial 6 -> 720`
- `triple 14 -> 42`

## 7. Why the Deeper Layers Use Bytecode

The reason is the same as in the Python/C/Java prototype:

- full Ruby, Lua, and Perl source semantics are too large for a compact demonstration,
- bytecode/IR boundaries give you stable executable objects,
- interpreters are easier to make generic when the next layer is already normalized.

In practice, this is exactly how real multi-language towers are usually made tractable:

- source language at the top where human readability matters,
- machine-oriented IRs lower down where generic interpretation matters.

## 8. What This Demonstrates Beyond N=3

The jump from `N = 3` to `N = 4` changes the qualitative story.

With `N = 4`, you can now see that the framework is not just a one-off "host interpreter + one nested VM" trick. It scales to:

- multiple fixed interpreters,
- multiple machine models,
- mixed source and bytecode layers,
- bottom programs that remain runtime data.

That is the main practical point:

> the framework scales when each new level is given a disciplined executable representation.

## 9. Limits

This prototype still omits most of the real complexity of Ruby, Lua, and Perl:

- strings,
- functions and closures,
- hashes/tables beyond plain arrays,
- objects/modules/classes,
- exceptions,
- coroutines,
- references and aliasing,
- real parser completeness.

Those are deliberate omissions. The objective is to make the **semantic tower** concrete, not to reimplement three production runtimes.

## 10. Summary

For `N = 4`, a practical instantiation with four new language families is:

```text
JavaScript interpreter
  -> fixed Ruby-family interpreter
    -> fixed Lua-family interpreter
      -> variable Perl-family program
```

That is exactly what the prototype in [js_ruby_lua_perl_chain](/Users/mathieuacher/SANDBOX/quine-N-proglang/js_ruby_lua_perl_chain) now does.
