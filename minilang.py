import sys
import re
from dataclasses import dataclass
from typing import List, Optional, Dict, Tuple

# ==============================================================================
# PHASE 1: LEXICAL ANALYZER (LEXER)
# ==============================================================================
TOKEN_SPEC = [
    ("FLOAT",    r"\d+\.\d+"),
    ("INT",      r"\d+"),
    ("ID",       r"[a-zA-Z_][a-zA-Z0-9_]*"),
    ("EQ",       r"=="),
    ("NEQ",      r"!="),
    ("LE",       r"<="),
    ("GE",       r">="),
    ("LT",       r"<"),
    ("GT",       r">"),
    ("ASSIGN",   r"="),
    ("PLUS",     r"\+"),
    ("MINUS",    r"-"),
    ("MUL",      r"\*"),
    ("DIV",      r"/"),
    ("LPAREN",   r"\("),
    ("RPAREN",   r"\)"),
    ("LBRACE",   r"\{"),
    ("RBRACE",   r"\}"),
    ("SEMI",     r";"),
    ("COMMENT",  r"//.*"),
    ("NEWLINE",  r"\n"),
    ("SKIP",     r"[ \t\r]+"),
    ("MISMATCH", r"."),
]

KEYWORDS = {"int", "float", "if", "else", "while", "read", "write"}

@dataclass
class Token:
    kind: str
    value: str
    line: int

class CompilerError(Exception):
    pass

def lex(source: str) -> List[Token]:
    tok_regex = "|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPEC)
    tokens: List[Token] = []
    line = 1
    for mo in re.finditer(tok_regex, source):
        kind = mo.lastgroup
        value = mo.group()
        if kind == "NEWLINE":
            line += 1
        elif kind in ("SKIP", "COMMENT"):
            continue
        elif kind == "ID" and value in KEYWORDS:
            tokens.append(Token(value.upper(), value, line))
        elif kind == "MISMATCH":
            raise CompilerError(f"[Lexical Error] Line {line}: Unexpected character '{value}'")
        else:
            tokens.append(Token(kind, value, line))
    tokens.append(Token("EOF", "", line))
    return tokens


# ==============================================================================
# PHASE 2: SYNTAX ANALYZER (PARSER & AST)
# ==============================================================================
@dataclass
class ASTNode:
    line: int

@dataclass
class Program(ASTNode):
    stmts: List[ASTNode]

@dataclass
class VarDecl(ASTNode):
    var_type: str
    name: str
    init: Optional[ASTNode]

@dataclass
class Assign(ASTNode):
    name: str
    value: ASTNode

@dataclass
class ReadStmt(ASTNode):
    name: str

@dataclass
class WriteStmt(ASTNode):
    expr: ASTNode

@dataclass
class IfStmt(ASTNode):
    cond: ASTNode
    then_body: List[ASTNode]
    else_body: Optional[List[ASTNode]]

@dataclass
class WhileStmt(ASTNode):
    cond: ASTNode
    body: List[ASTNode]

@dataclass
class BinOp(ASTNode):
    op: str
    left: ASTNode
    right: ASTNode

@dataclass
class Literal(ASTNode):
    val_type: str  # "int" or "float"
    value: str

@dataclass
class VarRef(ASTNode):
    name: str

class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

    def peek(self) -> Token:
        return self.tokens[self.pos]

    def match(self, *kinds: str) -> Token:
        tok = self.peek()
        if tok.kind in kinds:
            self.pos += 1
            return tok
        expected = " or ".join(kinds)
        raise CompilerError(f"[Syntax Error] Line {tok.line}: Expected {expected}, got {tok.kind} ('{tok.value}')")

    def parse(self) -> Program:
        stmts = []
        while self.peek().kind != "EOF":
            stmts.append(self.parse_stmt())
        return Program(line=1, stmts=stmts)

    def parse_block(self) -> List[ASTNode]:
        self.match("LBRACE")
        stmts = []
        while self.peek().kind not in ("RBRACE", "EOF"):
            stmts.append(self.parse_stmt())
        self.match("RBRACE")
        return stmts

    def parse_stmt(self) -> ASTNode:
        tok = self.peek()
        if tok.kind in ("INT", "FLOAT") and self.tokens[self.pos].value in ("int", "float"):
            t_tok = self.match(tok.kind)
            name = self.match("ID").value
            init = None
            if self.peek().kind == "ASSIGN":
                self.match("ASSIGN")
                init = self.parse_expr()
            self.match("SEMI")
            return VarDecl(tok.line, t_tok.value, name, init)
        elif tok.kind == "ID":
            name = self.match("ID").value
            self.match("ASSIGN")
            val = self.parse_expr()
            self.match("SEMI")
            return Assign(tok.line, name, val)
        elif tok.kind == "READ":
            self.match("READ")
            self.match("LPAREN")
            name = self.match("ID").value
            self.match("RPAREN")
            self.match("SEMI")
            return ReadStmt(tok.line, name)
        elif tok.kind == "WRITE":
            self.match("WRITE")
            self.match("LPAREN")
            expr = self.parse_expr()
            self.match("RPAREN")
            self.match("SEMI")
            return WriteStmt(tok.line, expr)
        elif tok.kind == "IF":
            return self.parse_if()
        elif tok.kind == "WHILE":
            self.match("WHILE")
            self.match("LPAREN")
            cond = self.parse_expr()
            self.match("RPAREN")
            body = self.parse_block()
            return WhileStmt(tok.line, cond, body)
        else:
            raise CompilerError(f"[Syntax Error] Line {tok.line}: Unexpected token '{tok.value}'")

    def parse_if(self) -> IfStmt:
        line = self.match("IF").line
        self.match("LPAREN")
        cond = self.parse_expr()
        self.match("RPAREN")
        then_body = self.parse_block()
        else_body = None
        if self.peek().kind == "ELSE":
            self.match("ELSE")
            if self.peek().kind == "IF":
                else_body = [self.parse_if()]
            else:
                else_body = self.parse_block()
        return IfStmt(line, cond, then_body, else_body)

    def parse_expr(self) -> ASTNode:
        return self.parse_rel()

    def parse_rel(self) -> ASTNode:
        node = self.parse_add()
        while self.peek().kind in ("EQ", "NEQ", "LT", "GT", "LE", "GE"):
            op = self.match(self.peek().kind).value
            right = self.parse_add()
            node = BinOp(node.line, op, node, right)
        return node

    def parse_add(self) -> ASTNode:
        node = self.parse_mul()
        while self.peek().kind in ("PLUS", "MINUS"):
            op = self.match(self.peek().kind).value
            right = self.parse_mul()
            node = BinOp(node.line, op, node, right)
        return node

    def parse_mul(self) -> ASTNode:
        node = self.parse_primary()
        while self.peek().kind in ("MUL", "DIV"):
            op = self.match(self.peek().kind).value
            right = self.parse_primary()
            node = BinOp(node.line, op, node, right)
        return node

    def parse_primary(self) -> ASTNode:
        tok = self.peek()
        if tok.kind == "INT":
            self.match("INT")
            return Literal(tok.line, "int", tok.value)
        elif tok.kind == "FLOAT":
            self.match("FLOAT")
            return Literal(tok.line, "float", tok.value)
        elif tok.kind == "ID":
            self.match("ID")
            return VarRef(tok.line, tok.value)
        elif tok.kind == "LPAREN":
            self.match("LPAREN")
            node = self.parse_expr()
            self.match("RPAREN")
            return node
        raise CompilerError(f"[Syntax Error] Line {tok.line}: Expected expression, got '{tok.value}'")


# ==============================================================================
# PHASE 3: SEMANTIC ANALYZER
# ==============================================================================
class SemanticAnalyzer:
    def __init__(self):
        self.symtab: Dict[str, str] = {}  # var_name -> "int" | "float"

    def analyze(self, node: ASTNode) -> Optional[str]:
        if isinstance(node, Program):
            for s in node.stmts:
                self.analyze(s)
        elif isinstance(node, VarDecl):
            if node.name in self.symtab:
                raise CompilerError(f"[Semantic Error] Line {node.line}: Duplicate declaration of '{node.name}'")
            self.symtab[node.name] = node.var_type
            if node.init is not None:
                init_type = self.analyze(node.init)
                if node.var_type == "int" and init_type == "float":
                    raise CompilerError(f"[Semantic Error] Line {node.line}: Cannot assign float to int variable '{node.name}'")
        elif isinstance(node, Assign):
            if node.name not in self.symtab:
                raise CompilerError(f"[Semantic Error] Line {node.line}: Undeclared variable '{node.name}'")
            val_type = self.analyze(node.value)
            if self.symtab[node.name] == "int" and val_type == "float":
                raise CompilerError(f"[Semantic Error] Line {node.line}: Type mismatch assigning float to int '{node.name}'")
        elif isinstance(node, ReadStmt):
            if node.name not in self.symtab:
                raise CompilerError(f"[Semantic Error] Line {node.line}: Undeclared variable '{node.name}' in read()")
        elif isinstance(node, WriteStmt):
            self.analyze(node.expr)
        elif isinstance(node, IfStmt):
            self.analyze(node.cond)
            for s in node.then_body:
                self.analyze(s)
            if node.else_body:
                for s in node.else_body:
                    self.analyze(s)
        elif isinstance(node, WhileStmt):
            self.analyze(node.cond)
            for s in node.body:
                self.analyze(s)
        elif isinstance(node, BinOp):
            lt = self.analyze(node.left)
            rt = self.analyze(node.right)
            if node.op in ("==", "!=", "<", ">", "<=", ">="):
                return "int"
            return "float" if ("float" in (lt, rt)) else "int"
        elif isinstance(node, Literal):
            return node.val_type
        elif isinstance(node, VarRef):
            if node.name not in self.symtab:
                raise CompilerError(f"[Semantic Error] Line {node.line}: Undeclared variable '{node.name}'")
            return self.symtab[node.name]
        return None


# ==============================================================================
# PHASE 4: INTERMEDIATE CODE GENERATION (THREE-ADDRESS CODE - TAC)
# ==============================================================================
TACInstr = Tuple[str, str, str, str]

class TACGenerator:
    def __init__(self):
        self.code: List[TACInstr] = []
        self.temp_count = 0
        self.label_count = 0

    def new_temp(self) -> str:
        self.temp_count += 1
        return f"t{self.temp_count}"

    def new_label(self) -> str:
        self.label_count += 1
        return f"L{self.label_count}"

    def emit(self, op: str, arg1: str = "", arg2: str = "", res: str = ""):
        self.code.append((op, arg1, arg2, res))

    def gen(self, node: ASTNode) -> str:
        if isinstance(node, Program):
            for s in node.stmts:
                self.gen(s)
        elif isinstance(node, VarDecl):
            if node.init is not None:
                val = self.gen(node.init)
                self.emit("=", val, "", node.name)
        elif isinstance(node, Assign):
            val = self.gen(node.value)
            self.emit("=", val, "", node.name)
        elif isinstance(node, ReadStmt):
            self.emit("READ", "", "", node.name)
        elif isinstance(node, WriteStmt):
            val = self.gen(node.expr)
            self.emit("WRITE", val, "", "")
        elif isinstance(node, IfStmt):
            cond = self.gen(node.cond)
            l_else = self.new_label()
            l_end = self.new_label()
            self.emit("IF_FALSE", cond, "", l_else)
            for s in node.then_body:
                self.gen(s)
            self.emit("GOTO", "", "", l_end)
            self.emit("LABEL", "", "", l_else)
            if node.else_body:
                for s in node.else_body:
                    self.gen(s)
            self.emit("LABEL", "", "", l_end)
        elif isinstance(node, WhileStmt):
            l_start = self.new_label()
            l_end = self.new_label()
            self.emit("LABEL", "", "", l_start)
            cond = self.gen(node.cond)
            self.emit("IF_FALSE", cond, "", l_end)
            for s in node.body:
                self.gen(s)
            self.emit("GOTO", "", "", l_start)
            self.emit("LABEL", "", "", l_end)
        elif isinstance(node, BinOp):
            l = self.gen(node.left)
            r = self.gen(node.right)
            t = self.new_temp()
            self.emit(node.op, l, r, t)
            return t
        elif isinstance(node, Literal):
            return node.value
        elif isinstance(node, VarRef):
            return node.name
        return ""

def format_tac(code: List[TACInstr]) -> str:
    lines = []
    for op, a1, a2, res in code:
        if op == "LABEL":
            lines.append(f"{res}:")
        elif op == "GOTO":
            lines.append(f"    goto {res}")
        elif op == "IF_FALSE":
            lines.append(f"    if_false {a1} goto {res}")
        elif op == "=":
            lines.append(f"    {res} = {a1}")
        elif op == "READ":
            lines.append(f"    read {res}")
        elif op == "WRITE":
            lines.append(f"    write {a1}")
        else:
            lines.append(f"    {res} = {a1} {op} {a2}")
    return "\n".join(lines)


# ==============================================================================
# PHASE 5: CODE OPTIMIZATION (Constant Folding + Dead Code Elimination)
# ==============================================================================
def is_num(s: str) -> bool:
    try:
        float(s)
        return True
    except ValueError:
        return False

def optimize_tac(code: List[TACInstr]) -> List[TACInstr]:
    # 1. Constant Folding
    folded: List[TACInstr] = []
    for op, a1, a2, res in code:
        if op in ("+", "-", "*", "/") and is_num(a1) and is_num(a2):
            v1, v2 = float(a1), float(a2)
            if op == "+": val = v1 + v2
            elif op == "-": val = v1 - v2
            elif op == "*": val = v1 * v2
            elif op == "/": val = v1 / v2 if v2 != 0 else 0
            out = str(int(val)) if ("." not in a1 and "." not in a2 and op != "/") else str(val)
            folded.append(("=", out, "", res))
        else:
            folded.append((op, a1, a2, res))

    # 2. Dead Code Elimination (only remove unreachable code that isn't a jump target)
    targets = {res for op, a1, a2, res in folded if op in ("GOTO", "IF_FALSE")}
    reachable: List[TACInstr] = []
    dead = False
    for instr in folded:
        op, _, _, res = instr
        if op == "LABEL" and res in targets:
            dead = False
        if not dead:
            reachable.append(instr)
        if op == "GOTO":
            dead = True

    used = set()
    for op, a1, a2, res in reachable:
        if a1: used.add(a1)
        if a2: used.add(a2)

    final_code: List[TACInstr] = []
    for instr in reachable:
        op, a1, a2, res = instr
        if op in ("=", "+", "-", "*", "/", "<", ">", "<=", ">=", "==", "!=") and res.startswith("t") and res not in used:
            continue  # Dead temporary eliminated
        final_code.append(instr)
    return final_code


# ==============================================================================
# PHASE 6: TARGET CODE GENERATION (WINDOWS x86-64 NASM ASSEMBLY)
# ==============================================================================
def generate_nasm(code: List[TACInstr], symtab: Dict[str, str]) -> str:
    vars_set = set(symtab.keys())
    for op, a1, a2, res in code:
        if op not in ("LABEL", "GOTO", "IF_FALSE", "WRITE") and res:
            vars_set.add(res)

    lines = [
        "extern printf",
        "extern scanf",
        "global main",
        "",
        "section .data",
        '    fmt_out db "%lld", 10, 0',
        '    fmt_in  db "%lld", 0',
        "",
        "section .bss",
    ]
    for v in sorted(vars_set):
        lines.append(f"    var_{v} resq 1")

    lines += [
        "",
        "section .text",
        "main:",
        "    push rbp",
        "    mov rbp, rsp",
        "    sub rsp, 32",  # Windows x64 shadow space
    ]

    def load_reg(operand: str, reg: str):
        if is_num(operand):
            val = int(float(operand))
            lines.append(f"    mov {reg}, {val}")
        else:
            lines.append(f"    mov {reg}, [rel var_{operand}]")

    rel_map = {
        "==": "sete", "!=": "setne",
        "<": "setl",  ">": "setg",
        "<=": "setle", ">=": "setge",
    }

    for op, a1, a2, res in code:
        if op == "LABEL":
            lines.append(f"{res}:")
        elif op == "GOTO":
            lines.append(f"    jmp {res}")
        elif op == "IF_FALSE":
            load_reg(a1, "rax")
            lines.append("    cmp rax, 0")
            lines.append(f"    je {res}")
        elif op == "=":
            load_reg(a1, "rax")
            lines.append(f"    mov [rel var_{res}], rax")
        elif op == "READ":
            lines.append("    lea rcx, [rel fmt_in]")
            lines.append(f"    lea rdx, [rel var_{res}]")
            lines.append("    call scanf")
        elif op == "WRITE":
            lines.append("    lea rcx, [rel fmt_out]")
            load_reg(a1, "rdx")
            lines.append("    call printf")
        elif op == "+":
            load_reg(a1, "rax")
            load_reg(a2, "rbx")
            lines.append("    add rax, rbx")
            lines.append(f"    mov [rel var_{res}], rax")
        elif op == "-":
            load_reg(a1, "rax")
            load_reg(a2, "rbx")
            lines.append("    sub rax, rbx")
            lines.append(f"    mov [rel var_{res}], rax")
        elif op == "*":
            load_reg(a1, "rax")
            load_reg(a2, "rbx")
            lines.append("    imul rax, rbx")
            lines.append(f"    mov [rel var_{res}], rax")
        elif op == "/":
            load_reg(a1, "rax")
            lines.append("    cqo")
            load_reg(a2, "rbx")
            lines.append("    idiv rbx")
            lines.append(f"    mov [rel var_{res}], rax")
        elif op in rel_map:
            load_reg(a1, "rax")
            load_reg(a2, "rbx")
            lines.append("    cmp rax, rbx")
            lines.append(f"    {rel_map[op]} al")
            lines.append("    movzx rax, al")
            lines.append(f"    mov [rel var_{res}], rax")

    lines += [
        "    mov rax, 0",
        "    add rsp, 32",
        "    pop rbp",
        "    ret",
    ]
    return "\n".join(lines)


# ==============================================================================
# DRIVER
# ==============================================================================
def compile_minilang(source: str, out_asm: str = "output.asm"):
    print("=== PHASE 1: LEXICAL ANALYSIS (TOKENS) ===")
    tokens = lex(source)
    for t in tokens[:25]:
        print(f"  {t}")
    if len(tokens) > 25:
        print(f"  ... ({len(tokens)} total tokens)")

    print("\n=== PHASE 2: SYNTAX ANALYSIS (AST) ===")
    ast = Parser(tokens).parse()
    print(f"  AST parsed successfully ({len(ast.stmts)} top-level statements).")

    print("\n=== PHASE 3: SEMANTIC ANALYSIS (SYMBOL TABLE) ===")
    sem = SemanticAnalyzer()
    sem.analyze(ast)
    print("  Symbol Table:", sem.symtab)

    print("\n=== PHASE 4: INTERMEDIATE CODE (ORIGINAL TAC) ===")
    tac_gen = TACGenerator()
    tac_gen.gen(ast)
    print(format_tac(tac_gen.code))

    print("\n=== PHASE 5: OPTIMIZED TAC (Constant Folding + Dead Code Elimination) ===")
    opt_tac = optimize_tac(tac_gen.code)
    print(format_tac(opt_tac))

    print(f"\n=== PHASE 6: TARGET CODE GENERATION ({out_asm}) ===")
    asm = generate_nasm(opt_tac, sem.symtab)
    with open(out_asm, "w") as f:
        f.write(asm)
    print(f"  NASM x86-64 assembly written to {out_asm}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python minilang.py <program.ml>")
        sys.exit(1)
    with open(sys.argv[1]) as f:
        src = f.read()
    try:
        compile_minilang(src, "output.asm")
    except CompilerError as e:
        print(e, file=sys.stderr)
        sys.exit(1)