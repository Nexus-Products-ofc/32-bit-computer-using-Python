import re
import os
import sys
import glob
from cpu import PC32Bit, montar


class CompiladorC:
    def __init__(self):
        self.asm = []
        self.vars = {}
        self.prox_end_var = 0x15000
        self.label_id = 0

    def novo_label(self, prefixo="L"):
        self.label_id += 1
        return f"{prefixo}_{self.label_id}"

    def alocar_var(self, nome):
        if nome not in self.vars:
            self.vars[nome] = self.prox_end_var
            self.prox_end_var += 1
        return self.vars[nome]

    def tokenizar(self, codigo):
        codigo = re.sub(r"//.*", "", codigo)
        codigo = re.sub(r"/\*.*?\*/", "", codigo, flags=re.DOTALL)
        padrao = r"0x[0-9a-fA-F]+|\d+|[a-zA-Z_]\w*|==|!=|<=|>=|[+\-*/%()\{\};=<>\*,]"
        return re.findall(padrao, codigo)

    def compilar(self, codigo_c):
        self.tokens = self.tokenizar(codigo_c)
        self.pos = 0
        self.asm.append("CALL main")
        self.asm.append("HLT")

        while self.pos < len(self.tokens):
            self.parse_funcao()

        if "main:" not in self.asm:
            raise ValueError("Erro: O arquivo .c está vazio ou não possui 'void main() { ... }'.")

        return "\n".join(self.asm)

    def atual(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def consumir(self, esperado=None):
        tok = self.atual()
        if esperado and tok != esperado:
            raise SyntaxError(f"Erro de sintaxe: esperado '{esperado}', encontrado '{tok}'")
        self.pos += 1
        return tok

    def parse_funcao(self):
        self.consumir()
        nome_func = self.consumir()
        self.consumir("(")
        if self.atual() == "void":
            self.consumir("void")
        self.consumir(")")
        self.asm.append(f"{nome_func}:")
        self.parse_bloco()
        self.asm.append("RET")

    def parse_bloco(self):
        self.consumir("{")
        while self.atual() != "}":
            self.parse_comando()
        self.consumir("}")

    def parse_comando(self):
        tok = self.atual()

        if tok == "int":
            self.consumir("int")
            if self.atual() == "*":
                self.consumir("*")
            nome = self.consumir()
            end = self.alocar_var(nome)
            if self.atual() == "=":
                self.consumir("=")
                self.parse_expressao()
                self.asm.append(f"MOV EBX, {end}")
                self.asm.append("STR [EBX], EAX")
            self.consumir(";")

        elif tok == "*":
            self.consumir("*")
            nome_ptr = self.consumir()
            end_ptr = self.vars[nome_ptr]
            self.consumir("=")
            self.parse_expressao()
            self.asm.append(f"MOV EBX, {end_ptr}")
            self.asm.append("LDR EBX, [EBX]")
            self.asm.append("STRB [EBX], EAX")
            self.consumir(";")

        elif tok == "if":
            self.consumir("if")
            self.consumir("(")
            lbl_else = self.novo_label("ELSE")
            lbl_fim = self.novo_label("ENDIF")
            self.parse_condicao(lbl_else)
            self.consumir(")")
            self.parse_bloco()
            self.asm.append(f"JMP {lbl_fim}")
            self.asm.append(f"{lbl_else}:")
            if self.atual() == "else":
                self.consumir("else")
                self.parse_bloco()
            self.asm.append(f"{lbl_fim}:")

        elif tok == "while":
            self.consumir("while")
            self.consumir("(")
            lbl_ini = self.novo_label("WHILE")
            lbl_fim = self.novo_label("ENDWHILE")
            self.asm.append(f"{lbl_ini}:")
            self.parse_condicao(lbl_fim)
            self.consumir(")")
            self.parse_bloco()
            self.asm.append(f"JMP {lbl_ini}")
            self.asm.append(f"{lbl_fim}:")

        elif tok == "print":
            self.consumir("print")
            self.consumir("(")
            self.parse_expressao()
            self.consumir(")")
            self.consumir(";")
            self.asm.append("OUT EAX")

        elif tok == "limpar_vram":
            self.consumir("limpar_vram")
            self.consumir("(")
            self.consumir(")")
            self.consumir(";")
            self.asm.append("CLRGPU")

        elif tok == "vsync":
            self.consumir("vsync")
            self.consumir("(")
            self.consumir(")")
            self.consumir(";")
            self.asm.append("VSYNC")

        elif tok == "pintar_linha_vram":
            self.consumir("pintar_linha_vram")
            self.consumir("(")
            self.parse_expressao()
            self.asm.append("PUSH EAX")
            self.consumir(",")
            self.parse_expressao()
            self.asm.append("PUSH EAX")
            self.consumir(",")
            self.parse_expressao()
            self.consumir(")")
            self.consumir(";")
            self.asm.append("MOV ECX, EAX")
            self.asm.append("POP EBX")
            self.asm.append("POP EAX")
            self.asm.append("FILLH")

        elif tok == "return":
            self.consumir("return")
            if self.atual() != ";":
                self.parse_expressao()
            self.consumir(";")
            self.asm.append("RET")

        else:
            nome = self.consumir()
            if self.atual() == "(":
                self.consumir("(")
                self.consumir(")")
                self.consumir(";")
                self.asm.append(f"CALL {nome}")
            elif self.atual() == "=":
                self.consumir("=")
                self.parse_expressao()
                end = self.vars[nome]
                self.asm.append(f"MOV EBX, {end}")
                self.asm.append("STR [EBX], EAX")
                self.consumir(";")

    def parse_condicao(self, label_falso):
        self.parse_expressao()
        self.asm.append("PUSH EAX")
        op = self.consumir()
        self.parse_expressao()
        self.asm.append("MOV EBX, EAX")
        self.asm.append("POP EAX")
        self.asm.append("CMP EAX, EBX")
        inverso = {"==": "JNE", "!=": "JE", "<": "JGE", ">": "JLE", "<=": "JG", ">=": "JL"}
        self.asm.append(f"{inverso[op]} {label_falso}")

    def parse_expressao(self):
        self.parse_termo()
        while self.atual() in ("+", "-"):
            op = self.consumir()
            self.asm.append("PUSH EAX")
            self.parse_termo()
            self.asm.append("MOV EBX, EAX")
            self.asm.append("POP EAX")
            self.asm.append("ADD EAX, EBX" if op == "+" else "SUB EAX, EBX")

    def parse_termo(self):
        self.parse_fator()
        while self.atual() in ("*", "/", "%"):
            op = self.consumir()
            self.asm.append("PUSH EAX")
            self.parse_fator()
            self.asm.append("MOV EBX, EAX")
            self.asm.append("POP EAX")
            if op == "*":
                self.asm.append("MUL EAX, EBX")
            elif op == "/":
                self.asm.append("DIV EAX, EBX")
            elif op == "%":
                self.asm.append("MOD EAX, EBX")

    def parse_fator(self):
        tok = self.atual()
        if tok == "(":
            self.consumir("(")
            self.parse_expressao()
            self.consumir(")")
        elif tok == "cor_luz":
            self.consumir("cor_luz")
            self.consumir("(")
            self.parse_expressao()
            self.asm.append("PUSH EAX")
            self.consumir(",")
            self.parse_expressao()
            self.consumir(")")

            self.asm.append("MOV EBX, 31")
            self.asm.append("MUL EAX, EBX")
            self.asm.append("MOV EBX, 100")
            self.asm.append("DIV EAX, EBX")
            self.asm.append("MOV EBX, 8")
            self.asm.append("MUL EAX, EBX")

            self.asm.append("POP EBX")
            self.asm.append("ADD EAX, EBX")
        elif tok == "*":
            self.consumir("*")
            nome = self.consumir()
            end = self.vars[nome]
            self.asm.append(f"MOV EBX, {end}")
            self.asm.append("LDR EBX, [EBX]")
            self.asm.append("LDR EAX, [EBX]")
        elif tok == "-":
            self.consumir("-")
            self.parse_fator()
            self.asm.append("MOV EBX, EAX")
            self.asm.append("MOV EAX, 0")
            self.asm.append("SUB EAX, EBX")
        elif tok[0].isdigit():
            val = int(self.consumir(), 0)
            self.asm.append(f"MOV EAX, {val}")
        else:
            nome = self.consumir()
            end = self.vars[nome]
            self.asm.append(f"MOV EBX, {end}")
            self.asm.append("LDR EAX, [EBX]")


if __name__ == "__main__":
    pasta = os.path.dirname(os.path.abspath(__file__))
    caminho_c = None

    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        caminho_c = sys.argv[1]
    else:
        arquivos_c = glob.glob(os.path.join(pasta, "*.c"))
        if not arquivos_c:
            print(f"Erro: Nenhum arquivo '.c' encontrado na pasta:\n{pasta}")
            sys.exit(1)
        elif len(arquivos_c) == 1:
            caminho_c = arquivos_c[0]
        else:
            print("Arquivos .c encontrados na pasta:")
            for idx, arq in enumerate(arquivos_c):
                print(f"  [{idx + 1}] {os.path.basename(arq)}")
            escolha = int(input("\nEscolha o número do arquivo para rodar na CPU: ")) - 1
            caminho_c = arquivos_c[escolha]

    print(f"Compilando e executando: {os.path.basename(caminho_c)}...\n")

    with open(caminho_c, "r", encoding="utf-8") as f:
        codigo_c = f.read()

    compilador = CompiladorC()
    assembly_gerado = compilador.compilar(codigo_c)

    pc = PC32Bit()
    bytecode = montar(assembly_gerado)
    pc.carregar_rom(bytecode)
    pc.executar()
