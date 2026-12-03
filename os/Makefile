.PHONY: all clean run run-headless

BUILD := build
KERNEL := $(BUILD)/kernel.bin
BOOT := $(BUILD)/boot.bin
IMAGE := $(BUILD)/rplus-os.img

all: $(IMAGE)

$(BUILD):
	mkdir -p $(BUILD)

$(KERNEL): kernel.rp | $(BUILD)
	cd .. && python3 -m rplus --freestanding os/$(KERNEL) os/kernel.rp

$(BOOT): boot.asm $(KERNEL)
	sectors=$$(python3 -c 'import math, os; print(math.ceil(os.path.getsize("$(KERNEL)") / 512))'); \
	test $$sectors -le 18 || (echo "kernel is too large for floppy loader" >&2; exit 1); \
	nasm -f bin -dKERNEL_SECTORS=$$sectors boot.asm -o $(BOOT)

$(IMAGE): $(BOOT) $(KERNEL)
	dd if=/dev/zero of=$(IMAGE) bs=512 count=19 status=none
	dd if=$(BOOT) of=$(IMAGE) conv=notrunc status=none
	dd if=$(KERNEL) of=$(IMAGE) bs=512 seek=1 conv=notrunc status=none

run: $(IMAGE)
	qemu-system-x86_64 -drive format=raw,file=$(IMAGE) -m 16M

run-headless: $(IMAGE)
	qemu-system-x86_64 -drive format=raw,file=$(IMAGE) -m 16M -display none -monitor none -serial none

clean:
	rm -rf $(BUILD)
