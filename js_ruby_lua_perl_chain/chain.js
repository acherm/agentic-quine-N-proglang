#!/usr/bin/env node
"use strict";

const fs = require("fs");
const path = require("path");

const ROOT = __dirname;
const PROGRAMS = path.join(ROOT, "programs");
const RUBY_VM = path.join(ROOT, "lua_vm.rbmini");
const LUA_VM = path.join(ROOT, "perl_vm.luasm");

const TOKEN_RE =
  /\s*(#.*$|[A-Za-z_][A-Za-z0-9_]*|\d+|==|!=|<=|>=|\|\||&&|[()=,+\-*/<>])/my;

function tokenize(source) {
  const tokens = [];
  let pos = 0;
  while (pos < source.length) {
    if (source.slice(pos).trim() === "") break;
    TOKEN_RE.lastIndex = pos;
    const match = TOKEN_RE.exec(source);
    if (!match) {
      throw new SyntaxError(`Unexpected MiniRuby input near ${JSON.stringify(source.slice(pos, pos + 40))}`);
    }
    const token = match[1];
    pos = TOKEN_RE.lastIndex;
    if (token.startsWith("#")) continue;
    tokens.push(token);
  }
  return tokens;
}

class RubyParser {
  constructor(source) {
    this.tokens = tokenize(source);
    this.pos = 0;
  }

  peek() {
    return this.tokens[this.pos] ?? null;
  }

  consume(expected = null) {
    const token = this.peek();
    if (token === null) throw new SyntaxError("Unexpected end of MiniRuby input");
    if (expected !== null && token !== expected) {
      throw new SyntaxError(`Expected ${expected}, got ${token}`);
    }
    this.pos += 1;
    return token;
  }

  parseProgram() {
    const out = [];
    while (this.peek() !== null) out.push(this.parseStmt());
    return out;
  }

  parseBlock(stopWords) {
    const out = [];
    while (this.peek() !== null && !stopWords.has(this.peek())) {
      out.push(this.parseStmt());
    }
    return out;
  }

  parseStmt() {
    const token = this.peek();
    if (token === "while") {
      this.consume("while");
      const cond = this.parseExpr();
      this.consume("do");
      const body = this.parseBlock(new Set(["end"]));
      this.consume("end");
      return { kind: "while", cond, body };
    }
    if (token === "if") {
      this.consume("if");
      const cond = this.parseExpr();
      this.consume("then");
      const thenBody = this.parseBlock(new Set(["else", "end"]));
      let elseBody = [];
      if (this.peek() === "else") {
        this.consume("else");
        elseBody = this.parseBlock(new Set(["end"]));
      }
      this.consume("end");
      return { kind: "if", cond, thenBody, elseBody };
    }
    if (
      token &&
      /^[A-Za-z_][A-Za-z0-9_]*$/.test(token) &&
      this.tokens[this.pos + 1] === "="
    ) {
      const name = this.consume();
      this.consume("=");
      return { kind: "assign", name, expr: this.parseExpr() };
    }
    return { kind: "expr", expr: this.parseExpr() };
  }

  parseExpr() {
    return this.parseOr();
  }

  parseOr() {
    let expr = this.parseAnd();
    while (this.peek() === "||") {
      const op = this.consume();
      expr = { kind: "binary", op, left: expr, right: this.parseAnd() };
    }
    return expr;
  }

  parseAnd() {
    let expr = this.parseEquality();
    while (this.peek() === "&&") {
      const op = this.consume();
      expr = { kind: "binary", op, left: expr, right: this.parseEquality() };
    }
    return expr;
  }

  parseEquality() {
    let expr = this.parseRelational();
    while (["==", "!="].includes(this.peek())) {
      const op = this.consume();
      expr = { kind: "binary", op, left: expr, right: this.parseRelational() };
    }
    return expr;
  }

  parseRelational() {
    let expr = this.parseAdditive();
    while (["<", "<=", ">", ">="].includes(this.peek())) {
      const op = this.consume();
      expr = { kind: "binary", op, left: expr, right: this.parseAdditive() };
    }
    return expr;
  }

  parseAdditive() {
    let expr = this.parseTerm();
    while (["+", "-"].includes(this.peek())) {
      const op = this.consume();
      expr = { kind: "binary", op, left: expr, right: this.parseTerm() };
    }
    return expr;
  }

  parseTerm() {
    let expr = this.parseUnary();
    while (["*", "/"].includes(this.peek())) {
      const op = this.consume();
      expr = { kind: "binary", op, left: expr, right: this.parseUnary() };
    }
    return expr;
  }

  parseUnary() {
    if (["!", "-"].includes(this.peek())) {
      const op = this.consume();
      return { kind: "unary", op, expr: this.parseUnary() };
    }
    return this.parsePrimary();
  }

  parsePrimary() {
    const token = this.peek();
    if (token === "(") {
      this.consume("(");
      const expr = this.parseExpr();
      this.consume(")");
      return expr;
    }
    if (/^\d+$/.test(token)) {
      this.consume();
      return { kind: "int", value: Number(token) };
    }
    if (/^[A-Za-z_][A-Za-z0-9_]*$/.test(token)) {
      const name = this.consume();
      if (this.peek() === "(") {
        this.consume("(");
        const args = [];
        if (this.peek() !== ")") {
          args.push(this.parseExpr());
          while (this.peek() === ",") {
            this.consume(",");
            args.push(this.parseExpr());
          }
        }
        this.consume(")");
        return { kind: "call", name, args };
      }
      return { kind: "var", name };
    }
    throw new SyntaxError(`Unexpected token ${token}`);
  }
}

class RubyRuntime {
  constructor(program, env) {
    this.program = program;
    this.env = env;
    this.output = [];
  }

  truthy(value) {
    return value ? 1 : 0;
  }

  evalExpr(expr) {
    switch (expr.kind) {
      case "int":
        return expr.value;
      case "var":
        if (!(expr.name in this.env)) {
          throw new ReferenceError(`Undefined MiniRuby variable ${expr.name}`);
        }
        return this.env[expr.name];
      case "unary": {
        const value = this.evalExpr(expr.expr);
        if (expr.op === "!") return value ? 0 : 1;
        if (expr.op === "-") return -Number(value);
        throw new Error(`Unsupported unary operator ${expr.op}`);
      }
      case "binary": {
        const left = this.evalExpr(expr.left);
        const right = this.evalExpr(expr.right);
        switch (expr.op) {
          case "+": return Number(left) + Number(right);
          case "-": return Number(left) - Number(right);
          case "*": return Number(left) * Number(right);
          case "/": return Math.trunc(Number(left) / Number(right));
          case "==": return this.truthy(left === right);
          case "!=": return this.truthy(left !== right);
          case "<": return this.truthy(Number(left) < Number(right));
          case "<=": return this.truthy(Number(left) <= Number(right));
          case ">": return this.truthy(Number(left) > Number(right));
          case ">=": return this.truthy(Number(left) >= Number(right));
          case "&&": return this.truthy(Boolean(left) && Boolean(right));
          case "||": return this.truthy(Boolean(left) || Boolean(right));
          default: throw new Error(`Unsupported binary operator ${expr.op}`);
        }
      }
      case "call":
        return this.callBuiltin(expr.name, expr.args.map((arg) => this.evalExpr(arg)));
      default:
        throw new Error(`Unsupported MiniRuby expression ${expr.kind}`);
    }
  }

  callBuiltin(name, args) {
    switch (name) {
      case "get": {
        const [seq, idx] = args;
        return seq[Number(idx)];
      }
      case "set": {
        const [seq, idx, value] = args;
        seq[Number(idx)] = value;
        return value;
      }
      case "push": {
        const [seq, value] = args;
        seq.push(value);
        return seq.length;
      }
      case "pop": {
        const [seq] = args;
        if (seq.length === 0) throw new Error("MiniRuby pop on empty array");
        return seq.pop();
      }
      case "len": {
        const [seq] = args;
        return seq.length;
      }
      case "read_int": {
        const pos = Number(this.env.input_pos || 0);
        if (pos >= this.env.inputs.length) throw new Error("MiniRuby read_int past end of input");
        const value = Number(this.env.inputs[pos]);
        this.env.input_pos = pos + 1;
        return value;
      }
      case "print": {
        const [value] = args;
        this.output.push(Number(value));
        return value;
      }
      default:
        throw new Error(`Unknown MiniRuby builtin ${name}`);
    }
  }

  execStmt(stmt) {
    switch (stmt.kind) {
      case "assign":
        this.env[stmt.name] = this.evalExpr(stmt.expr);
        return;
      case "expr":
        this.evalExpr(stmt.expr);
        return;
      case "if":
        if (this.evalExpr(stmt.cond)) {
          this.execBlock(stmt.thenBody);
        } else {
          this.execBlock(stmt.elseBody);
        }
        return;
      case "while":
        while (this.evalExpr(stmt.cond)) {
          this.execBlock(stmt.body);
        }
        return;
      default:
        throw new Error(`Unsupported MiniRuby statement ${stmt.kind}`);
    }
  }

  execBlock(statements) {
    for (const stmt of statements) this.execStmt(stmt);
  }

  run() {
    this.execBlock(this.program);
    return this.output;
  }
}

const LUA_OPS = {
  halt: 0,
  loadk: 1,
  move: 2,
  getarr: 3,
  setarr: 4,
  arrpush: 5,
  arrpop: 6,
  add: 7,
  mul: 8,
  gt: 9,
  eq: 10,
  jmp: 11,
  jz: 12,
  print: 13,
  readint: 14,
};

function assembleLua(pathname) {
  const lines = fs.readFileSync(pathname, "utf8").split(/\r?\n/);
  const cleaned = [];
  const labels = new Map();
  let pc = 0;
  for (const raw of lines) {
    const line = raw.split("#")[0].trim();
    if (!line) continue;
    if (line.endsWith(":")) {
      labels.set(line.slice(0, -1).trim(), pc);
      continue;
    }
    cleaned.push(line);
    pc += 1;
  }

  const ops = [];
  const a = [];
  const b = [];
  const c = [];
  for (const line of cleaned) {
    const parts = line.split(/\s+/);
    const opname = parts[0].toLowerCase();
    if (!(opname in LUA_OPS)) throw new Error(`Unknown MiniLua opcode ${opname}`);
    const parseArg = (raw, fallback = 0) => {
      if (raw === undefined) return fallback;
      if (labels.has(raw)) return labels.get(raw);
      return Number(raw);
    };
    ops.push(LUA_OPS[opname]);
    a.push(parseArg(parts[1]));
    b.push(parseArg(parts[2]));
    c.push(parseArg(parts[3]));
  }
  return { ops, a, b, c };
}

const PERL_OPS = {
  halt: 0,
  const: 1,
  load: 2,
  store: 3,
  add: 4,
  mul: 5,
  print: 6,
  goto: 7,
  if_gt: 8,
  read_int: 9,
};

function assemblePerl(pathname) {
  const lines = fs.readFileSync(pathname, "utf8").split(/\r?\n/);
  const cleaned = [];
  const labels = new Map();
  let pc = 0;
  for (const raw of lines) {
    const line = raw.split("#")[0].trim();
    if (!line) continue;
    if (line.endsWith(":")) {
      labels.set(line.slice(0, -1).trim(), pc);
      continue;
    }
    cleaned.push(line);
    pc += 1;
  }

  const ops = [];
  const args = [];
  let maxLocal = -1;
  for (const line of cleaned) {
    const parts = line.split(/\s+/);
    const opname = parts[0].toLowerCase();
    if (!(opname in PERL_OPS)) throw new Error(`Unknown MiniPerl opcode ${opname}`);
    let arg = 0;
    if (parts[1] !== undefined) {
      arg = labels.has(parts[1]) ? labels.get(parts[1]) : Number(parts[1]);
    }
    ops.push(PERL_OPS[opname]);
    args.push(arg);
    if (["load", "store"].includes(opname)) maxLocal = Math.max(maxLocal, arg);
  }
  return {
    name: path.basename(pathname, ".plasm"),
    ops,
    args,
    localCount: Math.max(1, maxLocal + 1),
  };
}

function runPerlDirect(program, inputs) {
  let ip = 0;
  const locals = Array(program.localCount).fill(0);
  const stack = [];
  const output = [];
  let inputPos = 0;

  while (true) {
    const op = program.ops[ip];
    const arg = program.args[ip];
    switch (op) {
      case 0:
        return output;
      case 1:
        stack.push(arg);
        ip += 1;
        break;
      case 2:
        stack.push(locals[arg]);
        ip += 1;
        break;
      case 3:
        locals[arg] = stack.pop();
        ip += 1;
        break;
      case 4: {
        const b = stack.pop();
        const a = stack.pop();
        stack.push(a + b);
        ip += 1;
        break;
      }
      case 5: {
        const b = stack.pop();
        const a = stack.pop();
        stack.push(a * b);
        ip += 1;
        break;
      }
      case 6:
        output.push(stack.pop());
        ip += 1;
        break;
      case 7:
        ip = arg;
        break;
      case 8: {
        const b = stack.pop();
        const a = stack.pop();
        ip = a > b ? arg : ip + 1;
        break;
      }
      case 9:
        if (inputPos >= inputs.length) throw new Error("MiniPerl read_int past end of input");
        stack.push(Number(inputs[inputPos]));
        inputPos += 1;
        ip += 1;
        break;
      default:
        throw new Error(`Unsupported MiniPerl opcode ${op}`);
    }
  }
}

function runChain(program, inputs) {
  const rubyAst = new RubyParser(fs.readFileSync(RUBY_VM, "utf8")).parseProgram();
  const luaProgram = assembleLua(LUA_VM);
  const env = {
    lua_ops: luaProgram.ops.slice(),
    lua_a: luaProgram.a.slice(),
    lua_b: luaProgram.b.slice(),
    lua_c: luaProgram.c.slice(),
    registers: Array(32).fill(0),
    arrays: [
      program.ops.slice(),
      program.args.slice(),
      Array(program.localCount).fill(0),
      [],
    ],
    inputs: inputs.map(Number),
    input_pos: 0,
  };
  const runtime = new RubyRuntime(rubyAst, env);
  return runtime.run();
}

function listPrograms() {
  return fs
    .readdirSync(PROGRAMS)
    .filter((name) => name.endsWith(".plasm"))
    .map((name) => name.replace(/\.plasm$/, ""))
    .sort();
}

function loadProgram(name) {
  const pathname = path.join(PROGRAMS, `${name}.plasm`);
  if (!fs.existsSync(pathname)) {
    throw new Error(`Unknown program ${name}. Available: ${listPrograms().join(", ")}`);
  }
  return assemblePerl(pathname);
}

function verifyOne(name, inputs) {
  const program = loadProgram(name);
  const direct = runPerlDirect(program, inputs);
  const chained = runChain(program, inputs);
  if (JSON.stringify(direct) !== JSON.stringify(chained)) {
    throw new Error(`Mismatch for ${name}: direct=${JSON.stringify(direct)} chained=${JSON.stringify(chained)}`);
  }
  return direct;
}

function printUsage() {
  console.log("Usage:");
  console.log("  node js_ruby_lua_perl_chain/chain.js run <program> [inputs...]");
  console.log("  node js_ruby_lua_perl_chain/chain.js direct <program> [inputs...]");
  console.log("  node js_ruby_lua_perl_chain/chain.js verify [program] [inputs...]");
}

function main(argv) {
  if (argv.length < 1) {
    printUsage();
    process.exit(1);
  }
  const [command, programName, ...rest] = argv;
  const inputs = rest.map(Number);

  if (command === "run") {
    const output = runChain(loadProgram(programName), inputs);
    console.log(output.join(" "));
    return;
  }

  if (command === "direct") {
    const output = runPerlDirect(loadProgram(programName), inputs);
    console.log(output.join(" "));
    return;
  }

  if (command === "verify") {
    if (programName) {
      const output = verifyOne(programName, inputs);
      console.log(`verified ${programName}: ${output.join(" ")}`);
      return;
    }
    const samples = {
      sum_to_n: [10],
      factorial: [6],
      triple: [14],
    };
    for (const [name, sampleInputs] of Object.entries(samples)) {
      const output = verifyOne(name, sampleInputs);
      console.log(`verified ${name} ${JSON.stringify(sampleInputs)}: ${output.join(" ")}`);
    }
    return;
  }

  printUsage();
  process.exit(1);
}

main(process.argv.slice(2));
