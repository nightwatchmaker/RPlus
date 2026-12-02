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

        writes = "\n".join(f"    write_text({json.dumps(message)});" for message in messages)
        return f'''typedef unsigned short u16;

typedef unsigned int u32;

static volatile u16 *const VGA = (volatile u16 *)0xB8000;
static u32 cursor = 0;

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

void kernel_main(void) {{
{writes}
    for (;;) {{ }}
}}
'''
