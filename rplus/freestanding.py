"""Freestanding 32-bit kernel backend for the first R+ OS slice."""

import json

from .ast import Call, ExpressionStatement, Literal, Program, Variable
from .compiler import CompileError


class FreestandingCompiler:
    """Lower a tiny checked R+ subset to libc-free VGA text-mode C."""

    def compile(self, program: Program) -> str:
        messages = []
        for statement in program.statements:
            if not isinstance(statement, ExpressionStatement) or not isinstance(statement.expression, Call):
                raise CompileError("freestanding mode currently supports only println(\"text\")")
            call = statement.expression
            if not isinstance(call.callee, Variable) or call.callee.name != "println" or len(call.arguments) != 1:
                raise CompileError("freestanding mode currently supports only println(\"text\")")
            value = call.arguments[0]
            if not isinstance(value, Literal) or not isinstance(value.value, str):
                raise CompileError("freestanding println requires a String literal")
            messages.append(value.value)

        writes = "\n".join(f"    write_text({json.dumps(message + chr(10))});" for message in messages)
        return f'''typedef unsigned char u8;
        typedef unsigned short u16;
        typedef unsigned int u32;

        static volatile u16 *const VGA = (volatile u16 *)0xB8000;
        static u32 cursor = 0;

        static inline void port_out(u16 port, u8 value) {{
            __asm__ volatile ("outb %b0, %w1" : : "a" (value), "Nd" (port));
        }}

        static inline u8 port_in(u16 port) {{
            u8 value;
            __asm__ volatile ("inb %w1, %b0" : "=a" (value) : "Nd" (port));
            return value;
        }}

        static u16 pit_counter(void) {{
            u8 low;
            u8 high;
            port_out(0x43, 0x00);
            low = port_in(0x40);
            high = port_in(0x40);
            return (u16)low | ((u16)high << 8);
        }}

        static void pit_wait_tick(void) {{
            port_out(0x43, 0x30);
            port_out(0x40, 0xff);
            port_out(0x40, 0xff);
            while (pit_counter() != 0) {{ }}
        }}

        static u8 gradient_color(u32 x, u32 phase) {{
            u32 shifted = (x - 32 + phase * 2) % 17;
            if (shifted < 4) return 10;
            if (shifted < 8) return 2;
            if (shifted < 12) return 14;
            if (shifted < 15) return 4;
            return 12;
        }}

        static void boot_frame(u32 phase) {{
            static const int dir_x[8] = {{ 0, 1, 1, 1, 0, -1, -1, -1 }};
            static const int dir_y[8] = {{ -1, -1, 0, 1, 1, 1, 0, -1 }};
            int cx = 40;
            int cy = 12;
            int radius = 8;
            int direction = (int)(phase % 8);

            for (u32 i = 0; i < 80 * 25; i++) VGA[i] = (u16)' ';
            for (int y = cy - radius; y <= cy + radius; y++) {{
                for (int x = cx - radius; x <= cx + radius; x++) {{
                    int dx = x - cx;
                    int dy = (y - cy) * 2;
                    int distance = dx * dx + dy * dy;
                    if (distance >= 45 && distance <= 85) {{
                        int dot = dx * dir_x[direction] + dy * dir_y[direction];
                        u8 color = gradient_color((u32)x, phase);
                        if (dot > 8) color = 15;
                        VGA[y * 80 + x] = (u16)'O' | ((u16)color << 8);
                    }}
                }}
            }}
            VGA[24 * 80 + 33] = (u16)'R' | (15 << 8);
            VGA[24 * 80 + 34] = (u16)'+' | (15 << 8);
            VGA[24 * 80 + 35] = (u16)' ' | (15 << 8);
            VGA[24 * 80 + 36] = (u16)'b' | (15 << 8);
            VGA[24 * 80 + 37] = (u16)'o' | (15 << 8);
            VGA[24 * 80 + 38] = (u16)'o' | (15 << 8);
            VGA[24 * 80 + 39] = (u16)'t' | (15 << 8);
            VGA[24 * 80 + 40] = (u16)'i' | (15 << 8);
            VGA[24 * 80 + 41] = (u16)'n' | (15 << 8);
            VGA[24 * 80 + 42] = (u16)'g' | (15 << 8);
            VGA[24 * 80 + 43] = (u16)'.' | (15 << 8);
        }}

        static void boot_screen(void) {{
            for (u32 frame = 0; frame < 55; frame++) {{
                boot_frame(frame);
                pit_wait_tick();
            }}
        }}

        static void write_text(const char *text) {{
            for (u32 i = 0; text[i] != 0; i++) {{
                if (text[i] == '\\n') {{
                    cursor = (cursor / 80 + 1) * 80;
                }} else {{
                    VGA[cursor++] = (u16)(unsigned char)text[i] | 0x0F00;
                    if (cursor >= 80 * 25) cursor = 0;
                }}
            }}
        }}

        static void idle(void) {{
            for (;;) {{
                __asm__ volatile ("hlt");
            }}
        }}

        void kernel_main(void) {{
            boot_screen();
{writes}
            idle();
        }}
'''
