extern printf
extern scanf
global main

section .data
    fmt_out db "%lld", 10, 0
    fmt_in  db "%lld", 0

section .bss
    var_i resq 1
    var_t1 resq 1
    var_t2 resq 1
    var_t3 resq 1
    var_t4 resq 1
    var_t5 resq 1
    var_t6 resq 1
    var_x resq 1

section .text
main:
    push rbp
    mov rbp, rsp
    sub rsp, 32
    mov rax, 12
    mov [rel var_t1], rax
    mov rax, 2
    mov rbx, [rel var_t1]
    add rax, rbx
    mov [rel var_t2], rax
    mov rax, [rel var_t2]
    mov [rel var_x], rax
    mov rax, 0
    mov [rel var_i], rax
    mov rax, [rel var_x]
    mov rbx, 20
    cmp rax, rbx
    setg al
    movzx rax, al
    mov [rel var_t3], rax
    mov rax, [rel var_t3]
    cmp rax, 0
    je L1
    lea rcx, [rel fmt_out]
    mov rdx, 100
    call printf
    jmp L2
L1:
    mov rax, [rel var_x]
    mov rbx, 14
    cmp rax, rbx
    sete al
    movzx rax, al
    mov [rel var_t4], rax
    mov rax, [rel var_t4]
    cmp rax, 0
    je L3
    lea rcx, [rel fmt_out]
    mov rdx, 14
    call printf
    jmp L4
L3:
    lea rcx, [rel fmt_out]
    mov rdx, 0
    call printf
L4:
L2:
L5:
    mov rax, [rel var_i]
    mov rbx, 5
    cmp rax, rbx
    setl al
    movzx rax, al
    mov [rel var_t5], rax
    mov rax, [rel var_t5]
    cmp rax, 0
    je L6
    lea rcx, [rel fmt_out]
    mov rdx, [rel var_i]
    call printf
    mov rax, [rel var_i]
    mov rbx, 1
    add rax, rbx
    mov [rel var_t6], rax
    mov rax, [rel var_t6]
    mov [rel var_i], rax
    jmp L5
L6:
    mov rax, 0
    add rsp, 32
    pop rbp
    ret