# R+ OS first boot slice

This is the first freestanding R+ target. The kernel source is `kernel.rp`; the R+ freestanding backend lowers its supported code into a libc-free 64-bit kernel that currently writes VGA text memory at `0xB8000`. The generated runtime now contains a pitch-aware framebuffer desktop scaffold, but framebuffer mode selection and mapping are the next integration slice.

The 512-byte BIOS boot sector loads the kernel, switches through protected mode into 64-bit long mode, and calls `kernel_main`. The image is intended for QEMU and a floppy-style raw disk layout.

Build the image from this directory:

```sh
make
```

The image is written to `build/rplus-os.img`. Run it in your normal desktop terminal as your regular user:

```sh
make run
```

Do not use `sudo make run`; `sudo` removes the desktop display authorization, so QEMU's GTK window cannot connect to your session. For a terminal-only smoke test, use:

```sh
make run-headless
```

The kernel ends in the interactive polling shell after printing its ready messages. QEMU will keep showing the last VGA frame until the VM is closed.


- real BIOS boot sector with `0x55AA` signature
- BIOS disk read of a separate kernel stage
- 64-bit long-mode handoff
- freestanding R+ kernel binary
- VGA text-mode boot screen with a green-to-red spinning ring for about three seconds
- VGA text-mode output

Not implemented yet:

- keyboard input
- memory management
- filesystems or persistence
- processes and syscalls
- graphics mode
- native GUI support

The kernel is intentionally tiny. New R+ constructs should only be added to freestanding mode when they have a defined libc-free runtime implementation.
