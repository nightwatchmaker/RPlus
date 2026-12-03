# 1080p Dynamic Desktop Design

## Intent
Turn the current 64-bit VGA text kernel into a real graphical R+ desktop target, beginning with a framebuffer-backed 1920x1080 desktop scaffold that can later host windows and apps.

## Goals
- Request and verify a 1920x1080 VBE linear framebuffer during the BIOS boot phase.
- Preserve the existing 64-bit long-mode handoff and R+ freestanding kernel path.
- Render pixels, a desktop background, taskbar, and a visible pointer-like cursor from kernel code.
- Keep rendering state separate from future window and shell state.
- Produce a QEMU-verifiable screenshot or framebuffer evidence, not only a successful compile.

## Non-goals for the first slice
- Persistent filesystem or executable applications.
- Hardware-accelerated graphics.
- Full compositing, multitasking, or a general-purpose window manager.
- Claiming arbitrary real hardware VBE compatibility before testing it.

## Approach
Use BIOS VBE services in the existing real-mode boot sector to locate an exact 1920x1080 32-bpp linear framebuffer mode. Store the selected mode's physical base and pitch in a low-memory handoff structure. Extend long-mode paging with identity mappings for the framebuffer, then let the generated freestanding R+ C runtime draw pixels through a small framebuffer API. The first desktop is a deterministic background, taskbar, icons, and software cursor; later slices add PS/2 mouse input and movable windows.

The existing VGA text path remains as a diagnostic fallback if VBE mode selection fails. The boot image will grow beyond the current tiny floppy budget if the kernel grows past the existing read window; the Makefile will keep an explicit size guard.

## Success criteria
- QEMU reaches a 1920x1080 VBE framebuffer mode and does not reset.
- The screenshot contains a pixel-rendered desktop and taskbar, not VGA text cells.
- Existing language tests and text-shell tests remain green.
- The build reports the selected mode parameters or a clear unsupported-mode failure.
