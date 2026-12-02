# R+ OS first boot slice

This is the first freestanding R+ target. The kernel source is `kernel.rp`; the R+ freestanding backend lowers its string-literal `println` calls into libc-free 32-bit code that writes VGA text memory at `0xB8000`.

The 512-byte BIOS boot sector loads the kernel, switches to 32-bit protected mode, and calls `kernel_main`. The image is intended for QEMU and a floppy-style raw disk layout.

Build the image from this directory:

```sh
make
```

The image is written to `build/rplus-os.img`. Run it with:

```sh
make run
```

Current scope:

- real BIOS boot sector with `0x55AA` signature
- BIOS disk read of a separate kernel stage
- 32-bit protected-mode handoff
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
