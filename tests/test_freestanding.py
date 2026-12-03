import unittest

from rplus.ast import Program
from rplus.freestanding import FreestandingCompiler
from rplus.lexer import Lexer
from rplus.parser import Parser


class FreestandingCompilerTests(unittest.TestCase):
    def test_kernel_contains_three_second_boot_animation(self):
        program = Parser(Lexer('println("ready")').tokenize()).parse()
        generated = FreestandingCompiler().compile(program)
        self.assertIn("static void boot_screen", generated)
        self.assertIn("typedef unsigned long long u64", generated)
        self.assertIn("frame < 55", generated)
        self.assertIn("gradient_color", generated)
        self.assertIn('write_text("ready\\n")', generated)
        self.assertIn('"hlt"', generated)
        self.assertIn("static void shell", generated)
        self.assertIn("commands: help, clear, halt", generated)
        self.assertIn("static void update_cursor", generated)
        self.assertIn("0x3d4", generated)
        self.assertIn('"pause"', generated)
        self.assertIn("typedef struct { u64 address; u32 pitch; u32 width; u32 height; u32 bpp; } Framebuffer", generated)
        self.assertIn("static void framebuffer_init", generated)
        self.assertIn("static void fill_rect", generated)
        self.assertIn("static void draw_desktop", generated)
        self.assertIn("TASKBAR_HEIGHT", generated)


if __name__ == "__main__":
    unittest.main()
