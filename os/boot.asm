[bits 16]
[org 0x7c00]

start:
    cli
    xor ax, ax
    mov ds, ax
    mov ss, ax
    mov sp, 0x7c00
    mov [boot_drive], dl

    mov ax, 0x0100
    mov es, ax
    xor bx, bx
    mov ah, 0x02
    mov al, KERNEL_SECTORS
    mov ch, 0
    mov cl, 2
    mov dh, 0
    mov dl, [boot_drive]
    int 0x13
    jc disk_error

    in al, 0x92
    or al, 2
    and al, 0xfe
    out 0x92, al

    xor ax, ax
    mov es, ax
    mov edi, 0x9000
    xor eax, eax
    mov ecx, 3072
    rep stosd

    mov dword [0x9000], 0xa003
    mov dword [0xa000], 0xb003
    mov dword [0xb000], 0x0083

    lgdt [gdt_descriptor]
    mov eax, cr0
    or eax, 1
    mov cr0, eax
    jmp 0x08:protected_mode

disk_error:
    mov si, disk_error_message
.print:
    lodsb
    test al, al
    jz .hang
    mov ah, 0x0e
    mov bx, 0x0007
    int 0x10
    jmp .print
.hang:
    hlt
    jmp .hang

[bits 32]
protected_mode:
    mov ax, 0x18
    mov ds, ax
    mov es, ax
    mov ss, ax

    mov eax, cr4
    or eax, 1 << 5
    mov cr4, eax

    mov eax, 0x9000
    mov cr3, eax

    mov ecx, 0xc0000080
    rdmsr
    or eax, 1 << 8
    wrmsr

    mov eax, cr0
    or eax, 1 << 31
    mov cr0, eax
    jmp 0x10:long_mode

[bits 64]
long_mode:
    mov ax, 0x18
    mov ds, ax
    mov es, ax
    mov ss, ax
    mov rsp, 0x90000
    mov rax, 0x1000
    call rax
.hang:
    cli
    hlt
    jmp .hang

[bits 16]
boot_drive: db 0
disk_error_message: db "R+ disk read failed", 0

gdt_start:
    dq 0x0000000000000000
gdt_code32:
    dw 0xffff, 0x0000
    db 0x00, 0x9a, 0xcf, 0x00
gdt_code64:
    dw 0xffff, 0x0000
    db 0x00, 0x9a, 0xaf, 0x00
gdt_data:
    dw 0xffff, 0x0000
    db 0x00, 0x92, 0xcf, 0x00
gdt_end:
gdt_descriptor:
    dw gdt_end - gdt_start - 1
    dd gdt_start

times 510 - ($ - $$) db 0
dw 0xaa55
