# PC32Bit Virtual Machine & Custom C Compiler

A 32-bit virtual computer emulator built in Python, featuring a custom subset-of-C compiler, a Numba JIT-compiled x64 CPU core, and a memory-mapped Pygame GPU with 256-color palette support and hardware-accelerated blitting.

---

## 1. Prerequisites & Installation

Make sure you have Python 3.8+ installed along with `numpy`, `numba`, and `pygame`.

```bash
pip install numpy numba pygame
```

### Project Structure
Ensure all core files and your `.c` programs are placed in the same directory:
* `cpu.py` — Custom Assembler (`montar`), Numba JIT CPU core (`executar_nucleo_jit`), and `PC32Bit` system orchestrator.
* `gpu.py` — Memory-mapped display controller (`320x240` resolution), 256-color palette generator, and keyboard/mouse I/O handler.
* `run.py` — Custom C-to-Assembly compiler (`CompiladorC`) and CLI runner.
* `*.c` — Source files written in the supported C dialect.

---

## 2. How to Use

### Running a Specific C File
Pass the target `.c` file path directly as a command-line argument:

```bash
python run.py 16_controle_teclado.c
```

### Interactive File Selector
If you run `run.py` without arguments, it will automatically scan the current directory for all `.c` files:
* If only **one** `.c` file exists, it compiles and runs immediately.
* If **multiple** `.c` files exist, an interactive menu appears in the terminal so you can pick the program by number:

```bash
python run.py
```

### Window & Input Controls
* **FPS Cap:** Locked smoothly at `60 FPS` via `vsync()`.
* **Mouse Lock:** The cursor is automatically captured upon startup (useful for 3D cameras or relative mouse movement).
* **Release Mouse:** Press `ESC` to unlock and show the OS cursor. Click inside the window again to re-lock it.

---

## 3. System Architecture (How It Works)

### Execution Pipeline
1. **Tokenization & Parsing (`run.py`):** `CompiladorC` strips comments, tokenizes the `.c` source code, and translates statements into custom assembly instructions.
2. **Assembly (`cpu.py`):** `montar()` resolves labels and encodes each instruction into a fixed 3-word bytecode format `[OPCODE, OPERAND_A, OPERAND_B]`.
3. **JIT Execution (`cpu.py`):** `PC32Bit` loads the bytecode into RAM at address `0x0000` and executes up to `250,000` cycles per batch using Numba's `@njit` machine-code compilation.
4. **Hardware Interrupts / Syscalls:** Special opcodes (`VSYNC`, `OUT`, `CLRGPU`, `FILLH`) pause the JIT loop to synchronize with the Pygame window or print to `stdout`.

### Memory Map (`131,072` 32-bit words / 512 KB)

| Address Range | Size / Purpose | Description |
| :--- | :--- | :--- |
| `0x0000` – `0x1FFF` | Program ROM / Code | Compiled bytecode loaded at startup (`EIP` starts at `0x0000`). |
| `0x2000` – `0x14BFF` | Video RAM (VRAM) | `320 x 240 = 76,800` pixels (1 byte per pixel). |
| `0x15000` – `0x17FFF` | Global / Local Variables | Static memory allocated sequentially by `CompiladorC`. |
| `0x18000` | Keyboard Bitmask | Read-only hardware port updated every frame. |
| `0x18001` | Mouse Delta X (`DX`) | Accumulated horizontal mouse movement while locked. |
| `0x18002` | Mouse Delta Y (`DY`) | Accumulated vertical mouse movement while locked. |
| `0x1FFFF` (downwards) | Call Stack | Stack pointer (`ESP`) initializes at `0x1FFFF` and grows downward. |

---

## 4. Hardware I/O & Graphics Specifications

### Keyboard Bitmask (`0x18000`)
Read `*teclado` (where `int *teclado = 0x18000;`) to inspect active keys via bitwise/modulo arithmetic:
* **Bit 0 (`+1`):** `W` or `Up Arrow`
* **Bit 1 (`+2`):** `S` or `Down Arrow`
* **Bit 2 (`+4`):** `A` or `Left Arrow`
* **Bit 3 (`+8`):** `D` or `Right Arrow`
* **Bit 4 (`+16`):** `Q`
* **Bit 5 (`+32`):** `E`

### Color Encoding & `cor_luz(base_color, brightness)`
Each pixel in VRAM uses an 8-bit value structured as `(brightness_level << 3) | base_color`:
* **Base Colors (`0–7`):** `0` Black, `1` White, `2` Red, `3` Green, `4` Blue, `5` Yellow, `6` Cyan, `7` Magenta.
* **Brightness (`0–100`):** Mapped internally to 32 shading levels (`0–31`).

---

## 5. Supported C Language Subset

Because `CompiladorC` is a lightweight single-pass compiler, keep the following syntax rules in mind when writing code:

* **Data Types:** Only 32-bit signed integers (`int`) and integer pointers (`int *ptr`). All variables share a global scope once declared.
* **Functions:** Must return `void` and accept no parameters (`void my_func() { ... }`). Use shared variables to pass arguments and return values. Entry point must be `void main()`.
* **Control Flow:** Supports `if (...) { ... }`, `else { ... }`, and `while (...) { ... }`. Curly braces `{ }` are mandatory for all blocks.
* **Comparisons:** `==`, `!=`, `<`, `>`, `<=`, `>=`. Compound boolean operators (`&&`, `||`) are not supported—use nested `if` blocks instead.
* **Arithmetic:** `+`, `-`, `*`, `/`, `%`, unary minus (`-x`), and parentheses. Fixed-point math (e.g., scale `256 = 1.0`) is recommended for fractional calculations.
* **Built-in Hardware Functions:**
  * `print(expr);` — Prints an integer value to the terminal (`[STDOUT C] -> value`).
  * `limpar_vram();` — Clears the entire `320x240` screen to black (`0x00`).
  * `pintar_linha_vram(vram_addr, width, color);` — Hardware-accelerated horizontal span fill (`FILLH` opcode).
  * `cor_luz(color_id, intensity)` — Expression helper that computes a shaded palette byte (`0–100` intensity).
  * `vsync();` — Renders the current VRAM buffer to the screen, polls input events, and caps execution to 60 FPS.
