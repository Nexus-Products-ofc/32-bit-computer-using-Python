import numpy as np
from numba import njit
from gpu import GPU

NOP     = 0x00
MOV_IMM = 0x01
MOV_REG = 0x02
ADD_REG = 0x03
SUB_REG = 0x04
MUL_REG = 0x05
DIV_REG = 0x06
MOD_REG = 0x07
CMP_REG = 0x08
JMP     = 0x09
JE      = 0x0A
JNE     = 0x0B
JG      = 0x0C
JL      = 0x0D
JGE     = 0x0E
JLE     = 0x0F
PUSH    = 0x10
POP     = 0x11
CALL    = 0x12
RET     = 0x13
STR_MEM = 0x14
LDR_MEM = 0x15
STR_B   = 0x16
LDR_B   = 0x17
OUT     = 0x18
VSYNC   = 0x19
CLR_GPU = 0x1A
FILL_H  = 0x1B
HLT     = 0xFF

REGS = {"EAX": 0, "EBX": 1, "ECX": 2, "EDX": 3, "ESI": 4, "EDI": 5, "EBP": 6, "ESP": 7}


def montar(codigo_asm):
    linhas = []
    labels = {}
    addr = 0

    for linha in codigo_asm.splitlines():
        linha = linha.split(";")[0].strip()
        if not linha:
            continue
        if ":" in linha:
            nome, resto = linha.split(":", 1)
            labels[nome.strip().upper()] = addr
            linha = resto.strip()
            if not linha:
                continue
        linhas.append(linha)
        addr += 3

    bytecode = []
    for linha in linhas:
        partes = linha.replace(",", " ").split()
        op = partes[0].upper()

        if op == "NOP":
            bytecode.extend([NOP, 0, 0])
        elif op == "MOV":
            d = REGS[partes[1].upper()]
            o = partes[2].upper()
            if o in REGS:
                bytecode.extend([MOV_REG, d, REGS[o]])
            elif o in labels:
                bytecode.extend([MOV_IMM, d, labels[o]])
            else:
                bytecode.extend([MOV_IMM, d, int(o, 0)])
        elif op == "ADD":
            bytecode.extend([ADD_REG, REGS[partes[1].upper()], REGS[partes[2].upper()]])
        elif op == "SUB":
            bytecode.extend([SUB_REG, REGS[partes[1].upper()], REGS[partes[2].upper()]])
        elif op == "MUL":
            bytecode.extend([MUL_REG, REGS[partes[1].upper()], REGS[partes[2].upper()]])
        elif op == "DIV":
            bytecode.extend([DIV_REG, REGS[partes[1].upper()], REGS[partes[2].upper()]])
        elif op == "MOD":
            bytecode.extend([MOD_REG, REGS[partes[1].upper()], REGS[partes[2].upper()]])
        elif op == "CMP":
            bytecode.extend([CMP_REG, REGS[partes[1].upper()], REGS[partes[2].upper()]])
        elif op == "JMP":
            bytecode.extend([JMP, labels[partes[1].upper()], 0])
        elif op == "JE":
            bytecode.extend([JE, labels[partes[1].upper()], 0])
        elif op == "JNE":
            bytecode.extend([JNE, labels[partes[1].upper()], 0])
        elif op == "JG":
            bytecode.extend([JG, labels[partes[1].upper()], 0])
        elif op == "JL":
            bytecode.extend([JL, labels[partes[1].upper()], 0])
        elif op == "JGE":
            bytecode.extend([JGE, labels[partes[1].upper()], 0])
        elif op == "JLE":
            bytecode.extend([JLE, labels[partes[1].upper()], 0])
        elif op == "PUSH":
            bytecode.extend([PUSH, REGS[partes[1].upper()], 0])
        elif op == "POP":
            bytecode.extend([POP, REGS[partes[1].upper()], 0])
        elif op == "CALL":
            bytecode.extend([CALL, labels[partes[1].upper()], 0])
        elif op == "RET":
            bytecode.extend([RET, 0, 0])
        elif op == "STR":
            bytecode.extend([STR_MEM, REGS[partes[1].strip("[]").upper()], REGS[partes[2].upper()]])
        elif op == "LDR":
            bytecode.extend([LDR_MEM, REGS[partes[1].upper()], REGS[partes[2].strip("[]").upper()]])
        elif op == "STRB":
            bytecode.extend([STR_B, REGS[partes[1].strip("[]").upper()], REGS[partes[2].upper()]])
        elif op == "LDRB":
            bytecode.extend([LDR_B, REGS[partes[1].upper()], REGS[partes[2].strip("[]").upper()]])
        elif op == "OUT":
            bytecode.extend([OUT, REGS[partes[1].upper()], 0])
        elif op == "VSYNC":
            bytecode.extend([VSYNC, 0, 0])
        elif op == "CLRGPU":
            bytecode.extend([CLR_GPU, 0, 0])
        elif op == "FILLH":
            bytecode.extend([FILL_H, 0, 0])
        elif op == "HLT":
            bytecode.extend([HLT, 0, 0])

    return bytecode


# --- NÚCLEO DA CPU COMPILADO NATIVAMENTE EM X64 VIA NUMBA JIT ---
@njit
def executar_nucleo_jit(ram, regs, estado, max_ciclos):
    eip = estado[0]
    zf = estado[1]
    sf = estado[2]
    halted = estado[3]
    estado[4] = 0
    tam_ram = len(ram)
    ciclos = 0

    while halted == 0 and ciclos < max_ciclos:
        if eip < 0 or eip + 2 >= tam_ram:
            halted = 1
            break

        op = ram[eip]
        a = ram[eip + 1]
        b = ram[eip + 2]
        eip += 3
        ciclos += 1

        if op == NOP:
            pass
        elif op == MOV_IMM:
            regs[a] = np.int32(b)
        elif op == MOV_REG:
            regs[a] = regs[b]
        elif op == ADD_REG:
            r = np.int32(regs[a] + regs[b])
            regs[a] = r
            zf = 1 if r == 0 else 0
            sf = 1 if r < 0 else 0
        elif op == SUB_REG:
            r = np.int32(regs[a] - regs[b])
            regs[a] = r
            zf = 1 if r == 0 else 0
            sf = 1 if r < 0 else 0
        elif op == MUL_REG:
            r = np.int32(regs[a] * regs[b])
            regs[a] = r
            zf = 1 if r == 0 else 0
            sf = 1 if r < 0 else 0
        elif op == DIV_REG:
            if regs[b] != 0:
                r = np.int32(int(regs[a] / regs[b]))
                regs[a] = r
                zf = 1 if r == 0 else 0
                sf = 1 if r < 0 else 0
        elif op == MOD_REG:
            if regs[b] != 0:
                r = np.int32(regs[a] % regs[b])
                regs[a] = r
                zf = 1 if r == 0 else 0
                sf = 1 if r < 0 else 0
        elif op == CMP_REG:
            r = np.int32(regs[a] - regs[b])
            zf = 1 if r == 0 else 0
            sf = 1 if r < 0 else 0
        elif op == JMP:
            eip = a
        elif op == JE:
            if zf == 1:
                eip = a
        elif op == JNE:
            if zf == 0:
                eip = a
        elif op == JG:
            if zf == 0 and sf == 0:
                eip = a
        elif op == JL:
            if sf == 1:
                eip = a
        elif op == JGE:
            if sf == 0:
                eip = a
        elif op == JLE:
            if zf == 1 or sf == 1:
                eip = a
        elif op == PUSH:
            ram[regs[7]] = regs[a]
            regs[7] -= 1
        elif op == POP:
            regs[7] += 1
            regs[a] = ram[regs[7]]
        elif op == CALL:
            ram[regs[7]] = eip
            regs[7] -= 1
            eip = a
        elif op == RET:
            regs[7] += 1
            eip = ram[regs[7]]
        elif op == STR_MEM:
            end = regs[a]
            if 0 <= end < tam_ram:
                ram[end] = regs[b]
        elif op == LDR_MEM:
            end = regs[b]
            if 0 <= end < tam_ram:
                regs[a] = ram[end]
        elif op == STR_B:
            end = regs[a]
            if 0 <= end < tam_ram:
                ram[end] = regs[b] & 0xFF
        elif op == LDR_B:
            end = regs[b]
            if 0 <= end < tam_ram:
                regs[a] = ram[end] & 0xFF
        elif op == CLR_GPU:
            for idx in range(0x2000, 0x14C00):
                ram[idx] = 0
        elif op == FILL_H:
            ini = regs[0]
            qtd = regs[1]
            cor = regs[2] & 0xFF
            if 0 <= ini and ini + qtd <= tam_ram and qtd > 0:
                for idx in range(ini, ini + qtd):
                    ram[idx] = cor
        elif op == VSYNC:
            estado[0] = eip
            estado[1] = zf
            estado[2] = sf
            estado[3] = halted
            estado[4] = 1
            return
        elif op == OUT:
            estado[0] = eip
            estado[1] = zf
            estado[2] = sf
            estado[3] = halted
            estado[4] = 2
            estado[5] = regs[a]
            return
        elif op == HLT:
            halted = 1
            break

    estado[0] = eip
    estado[1] = zf
    estado[2] = sf
    estado[3] = halted


class PC32Bit:
    def __init__(self):
        self.ram = np.zeros(131072, dtype=np.int32)
        self.regs = np.zeros(8, dtype=np.int32)
        self.regs[7] = 0x1FFFF
        self.estado = np.zeros(6, dtype=np.int32)
        self.gpu = GPU(self.ram, vram_inicio=0x2000, porta_teclado=0x18000)

    def carregar_rom(self, bytecode):
        for i, b in enumerate(bytecode):
            self.ram[i] = b

    def executar(self):
        while self.estado[3] == 0 and self.gpu.aberta:
            executar_nucleo_jit(self.ram, self.regs, self.estado, 250000)

            evento = self.estado[4]
            if evento == 1:
                self.gpu.atualizar_tela()
            elif evento == 2:
                print(f"[STDOUT C] -> {self.estado[5]}")
            else:
                self.gpu.processar_eventos()

        self.gpu.atualizar_tela()
        self.gpu.manter_aberta()
