# Mini-Lang Compiler

A from-scratch compiler for **Mini-Lang**, a small imperative programming language designed and implemented in pure **Python 3** without external compiler frameworks (no LLVM, ANTLR, or PLY). It translates high-level Mini-Lang source code through all six standard compilation phases down to executable **x86-64 NASM Assembly**.

---

## Features & Language Specification

- **Data Types:** `int` and `float`
- **Variables:** Declaration, initialization, and assignment
- **Operators:**
  - Arithmetic: `+`, `-`, `*`, `/`
  - Relational: `==`, `!=`, `<`, `>`, `<=`, `>=`
- **Input / Output:** `read(variable);` and `write(expression);`
- **Control Flow:**
  - Conditionals: `if`, `else if`, `else`
  - Loops: `while`
- **Comments:** Single-line comments using `//`

### Formal Grammar (BNF)

```bnf
program     ::= stmt* EOF
stmt        ::= var_decl | assign | read_stmt | write_stmt | if_stmt | while_stmt
var_decl    ::= ("int" | "float") ID ("=" expr)? ";"
assign      ::= ID "=" expr ";"
read_stmt   ::= "read" "(" ID ")" ";"
write_stmt  ::= "write" "(" expr ")" ";"
if_stmt     ::= "if" "(" expr ")" block ("else" (if_stmt | block))?
while_stmt  ::= "while" "(" expr ")" block
block       ::= "{" stmt* "}"

expr        ::= rel
rel         ::= add ( ("==" | "!=" | "<" | ">" | "<=" | ">=") add )*
add         ::= mul ( ("+" | "-") mul )*
mul         ::= primary ( ("*" | "/") primary )*
primary     ::= INT_LIT | FLOAT_LIT | ID | "(" expr ")"
```

---

## Compilation Phases

1. **Lexical Analysis (Lexer):** Scans the raw source code using regular expressions and emits a stream of categorized tokens (keywords, identifiers, literals, operators, separators, punctuators). Reports unexpected characters with line numbers.
2. **Syntax Analysis (Parser & AST):** Implements a recursive-descent parser based on the BNF grammar to construct an Abstract Syntax Tree (AST) and report syntax errors.
3. **Semantic Analysis:** Maintains a symbol table to validate variable declarations, preventing:
   - Undeclared variable usage
   - Duplicate declarations
   - Type mismatches (e.g., assigning a `float` to an `int`)
4. **Intermediate Code Generation (TAC):** Translates the AST into linear Three-Address Code (TAC) using generated temporary variables (`t1`, `t2`, ...) and labels (`L1`, `L2`, ...).
5. **Code Optimization:** Performs two optimization passes on the TAC and prints both the original and optimized IR:
   - **Constant Folding:** Evaluates constant arithmetic expressions at compile time (e.g., `t1 = 3 * 4` → `t1 = 12`).
   - **Dead Code Elimination:** Removes unreachable instructions (while preserving jump target labels) and unused temporary assignments.
6. **Target Code Generation (NASM x86-64):** Translates the optimized TAC into NASM assembly (`output.asm`) using C standard library calls (`printf` / `scanf`) for I/O. Configured for the **Windows x64 ABI** (`rcx`/`rdx`, 32-byte shadow space, `%lld`).

---

## Tools Used

| Tool | Purpose |
| :--- | :--- |
| **Python 3.8+** | Host language for the compiler (`re`, `dataclasses`, `sys` — standard library only) |
| **NASM** | Netwide Assembler — assembles `output.asm` into an object file (`output.o`) |
| **GCC (MinGW-w64 / Linux)** | Links `output.o` with the C runtime library to produce the final executable |

---

## Project Structure

```text
Compiler/
├── minilang.py     # Complete 6-phase Mini-Lang compiler
├── test.ml         # Sample Mini-Lang test program
├── output.asm      # Generated NASM x86-64 assembly (created on compile)
├── output.o        # Assembled object file (created by NASM)
├── program.exe     # Final executable (created by GCC)
└── README.md       # Documentation
```

---

## Usage

### 1. Write a Mini-Lang Program (`test.ml`)

```c
int x = 2 + 3 * 4;
int i = 0;

if (x > 20) {
    write(100);
} else if (x == 14) {
    write(14);
} else {
    write(0);
}

while (i < 5) {
    write(i);
    i = i + 1;
}
```

### 2. Compile, Assemble, Link, and Run (Windows PowerShell)

```powershell
# 1. Compile Mini-Lang source to NASM assembly
python minilang.py test.ml

# 2. Assemble with NASM (Windows 64-bit format)
nasm -f win64 output.asm -o output.o

# 3. Link with GCC (MinGW-w64)
gcc output.o -o program.exe

# 4. Run the executable
.\program.exe
```

### Expected Output

```text
14
0
1
2
3
4
```

---

## Error Detection

The compiler reports errors with the exact phase and line number:

- **Lexical Error:** Illegal characters (e.g., `int a = 5 @ 2;`)
- **Syntax Error:** Missing semicolons, unmatched braces, malformed expressions (e.g., `int a = 5`)
- **Semantic Error:** Undeclared variables (`y = 10;`), duplicate declarations (`int x = 1; int x = 2;`), or incompatible type assignments (`int a = 3.14;`)