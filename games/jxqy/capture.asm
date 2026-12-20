; LOADFIX runs MAIN in the same private mount as this DOS observer.
; Save the relocated image at the Microsoft LINK manager's DOS version query.
bits 16
org 100h
    mov ax, 3521h
    int 21h
    mov [old], bx
    mov [old+2], es
    mov dx, handler
    mov ax, 2521h
    int 21h
    mov dx, (endcode-$$+10fh)/16
    mov ax, 3100h
    int 21h

old: dd 0
name: db 'STATE.BIN',0

handler:
    push bp
    mov bp, sp
    cmp word [ss:bp+2], 0bfah
    pop bp
    jne forward
    cmp ah, 30h
    je capture
forward:
    jmp far [cs:old]

capture:
    mov ax, 6200h
    pushf
    call far [cs:old]
    mov bp, bx
    add bp, 10h
    push cs
    pop ds
    mov dx, name
    xor cx, cx
    mov ah, 3ch
    pushf
    call far [cs:old]
    jc error
    mov bx, ax
    mov [buf], bp
    mov [buf+2], ss
    mov [buf+4], sp
    mov si, sp
    mov ax, [ss:si]
    mov [buf+6], ax
    mov ax, [ss:si+2]
    mov [buf+8], ax

; Save the base, stack and INT return address, then six 32 KiB chunks.
    mov dx, buf
    mov cx, 10
    mov ah, 40h
    pushf
    call far [cs:old]

    mov si, 6
.loop:
    mov ds, bp
    xor dx, dx
    mov cx, 8000h
    mov ah, 40h
    pushf
    call far [cs:old]
    add bp, 800h
    dec si
    jnz .loop
    mov ah, 3eh
    pushf
    call far [cs:old]
    mov ax, 4c00h
    jmp far [cs:old]

error:
    mov ax, 4c01h
    jmp far [cs:old]

buf: times 10 db 0
endcode:
