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
        return f'''typedef unsigned long long u64;
        typedef unsigned char u8;
        typedef unsigned short u16;
        typedef unsigned int u32;

        static volatile u16 *const VGA = (volatile u16 *)0xB8000;
        static u32 cursor = 0;

        typedef struct {{ u64 address; u32 pitch; u32 width; u32 height; u32 bpp; }} Framebuffer;
        static volatile Framebuffer *const FRAMEBUFFER_HANDOFF = (volatile Framebuffer *)0x7200;
        static Framebuffer framebuffer;
        static int framebuffer_ready = 0;
        #define TASKBAR_HEIGHT 64

        static void framebuffer_init(void) {{
            framebuffer.address = FRAMEBUFFER_HANDOFF->address;
            framebuffer.pitch = FRAMEBUFFER_HANDOFF->pitch;
            framebuffer.width = FRAMEBUFFER_HANDOFF->width;
            framebuffer.height = FRAMEBUFFER_HANDOFF->height;
            framebuffer.bpp = FRAMEBUFFER_HANDOFF->bpp;
            framebuffer_ready = framebuffer.address != 0 && framebuffer.bpp == 32;
        }}

        static void put_pixel(u32 x, u32 y, u32 color) {{
            if (!framebuffer_ready || x >= framebuffer.width || y >= framebuffer.height) return;
            volatile u32 *pixels = (volatile u32 *)(u64)framebuffer.address;
            pixels[y * (framebuffer.pitch / 4) + x] = color;
        }}

        static void fill_rect(u32 x, u32 y, u32 width, u32 height, u32 color) {{
            if (!framebuffer_ready) return;
            if (x >= framebuffer.width || y >= framebuffer.height) return;
            if (width > framebuffer.width - x) width = framebuffer.width - x;
            if (height > framebuffer.height - y) height = framebuffer.height - y;
            for (u32 row = 0; row < height; row++) {{
                for (u32 column = 0; column < width; column++) put_pixel(x + column, y + row, color);
            }}
        }}

        static void draw_desktop(void) {{
            if (!framebuffer_ready) return;
            fill_rect(0, 0, framebuffer.width, framebuffer.height, 0x18243b);
            fill_rect(0, framebuffer.height - TASKBAR_HEIGHT, framebuffer.width, TASKBAR_HEIGHT, 0x101522);
            fill_rect(24, 24, 96, 96, 0x2f80ed);
            fill_rect(144, 24, 96, 96, 0x9b59b6);
            fill_rect(264, 24, 96, 96, 0x27ae60);
            fill_rect(260, 220, 1120, 680, 0x202b44);
            fill_rect(260, 220, 1120, 44, 0x34476b);
            fill_rect(284, 284, 1072, 560, 0x111827);
            fill_rect(28, framebuffer.height - TASKBAR_HEIGHT + 12, 40, 40, 0x2f80ed);
        }}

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

        static void update_cursor(void) {{
            u16 position = (u16)cursor;
            port_out(0x3d4, 0x0a);
            port_out(0x3d5, 0x0e);
            port_out(0x3d4, 0x0b);
            port_out(0x3d5, 0x0f);
            port_out(0x3d4, 0x0f);
            port_out(0x3d5, (u8)(position & 0xff));
            port_out(0x3d4, 0x0e);
            port_out(0x3d5, (u8)(position >> 8));
        }}

        static void put_char(char character) {{
            if (character == '\\n') {{
                cursor = (cursor / 80 + 1) * 80;
            }} else if (character == '\\b') {{
                if (cursor > 0) cursor--;
                VGA[cursor] = (u16)' ' | 0x0F00;
            }} else {{
                VGA[cursor++] = (u16)(unsigned char)character | 0x0F00;
            }}
            if (cursor >= 80 * 25) cursor = 0;
            update_cursor();
        }}

        static void clear_screen(void) {{
            for (u32 i = 0; i < 80 * 25; i++) VGA[i] = (u16)' ' | 0x0F00;
            cursor = 0;
            update_cursor();
        }}

        static void write_text(const char *text) {{
            for (u32 i = 0; text[i] != 0; i++) put_char(text[i]);
        }}

        static u8 keyboard_scan_code(void) {{
            while ((port_in(0x64) & 1) == 0) __asm__ volatile ("pause");
            return port_in(0x60);
        }}

        static char keyboard_character(u8 scan_code) {{
            switch (scan_code) {{
                case 0x02: return '1'; case 0x03: return '2'; case 0x04: return '3';
                case 0x05: return '4'; case 0x06: return '5'; case 0x07: return '6';
                case 0x08: return '7'; case 0x09: return '8'; case 0x0a: return '9';
                case 0x0b: return '0'; case 0x0e: return '\\b'; case 0x1c: return '\\n';
                case 0x10: return 'q'; case 0x11: return 'w'; case 0x12: return 'e';
                case 0x13: return 'r'; case 0x14: return 't'; case 0x15: return 'y';
                case 0x16: return 'u'; case 0x17: return 'i'; case 0x18: return 'o';
                case 0x19: return 'p'; case 0x1e: return 'a'; case 0x1f: return 's';
                case 0x20: return 'd'; case 0x21: return 'f'; case 0x22: return 'g';
                case 0x23: return 'h'; case 0x24: return 'j'; case 0x25: return 'k';
                case 0x26: return 'l'; case 0x2c: return 'z'; case 0x2d: return 'x';
                case 0x2e: return 'c'; case 0x2f: return 'v'; case 0x30: return 'b';
                case 0x31: return 'n'; case 0x32: return 'm'; case 0x39: return ' ';
                default: return 0;
            }}
        }}

        static int string_equal(const char *left, const char *right) {{
            u32 i = 0;
            while (left[i] != 0 && right[i] != 0) {{
                if (left[i] != right[i]) return 0;
                i++;
            }}
            return left[i] == 0 && right[i] == 0;
        }}

        static void idle(void);

        static void shell(void) {{
            char line[64];
            u32 length = 0;
            write_text("R+ shell ready\\nR+> ");
            for (;;) {{
                u8 scan_code = keyboard_scan_code();
                if (scan_code & 0x80) continue;
                char character = keyboard_character(scan_code);
                if (character == 0) continue;
                if (character == '\\b') {{
                    if (length > 0) {{
                        length--;
                        put_char('\\b');
                    }}
                    continue;
                }}
                if (character == '\\n') {{
                    line[length] = 0;
                    write_text("\\n");
                    if (string_equal(line, "help")) write_text("commands: help, clear, halt\\n");
                    else if (string_equal(line, "clear")) clear_screen();
                    else if (string_equal(line, "halt")) idle();
                    else if (length != 0) write_text("unknown command\\n");
                    length = 0;
                    write_text("R+> ");
                    continue;
                }}
                if (length < sizeof(line) - 1) {{
                    line[length++] = character;
                    put_char(character);
                }}
            }}
        }}

        static void idle(void) {{
            for (;;) {{
                __asm__ volatile ("hlt");
            }}
        }}

        void kernel_main(void) {{
            framebuffer_init();
            draw_desktop();
            boot_screen();
            clear_screen();
{writes}
            shell();
        }}
'''
