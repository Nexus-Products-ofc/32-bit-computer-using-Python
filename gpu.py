import pygame
import time
import numpy as np


class GPU:
    def __init__(self, ram, vram_inicio=0x2000, porta_teclado=0x18000, largura=320, altura=240, escala=3):
        self.ram = ram
        self.vram_inicio = vram_inicio
        self.porta_teclado = porta_teclado  # 0x18000: Teclas | 0x18001: Mouse DX | 0x18002: Mouse DY
        self.largura = largura
        self.altura = altura
        self.escala = escala
        self.aberta = True
        self.mouse_travado = True

        self.frames = 0
        self.ultimo_tempo = time.time()
        self.fps_atual = 0.0

        pygame.init()
        self.janela = pygame.display.set_mode((largura * escala, altura * escala))
        pygame.display.set_caption(f"PC Virtual 32-Bit | FPS: 0 | [ESC] Solta Mouse")
        self.clock = pygame.time.Clock()

        # Ativa trava de mouse (Mouse Lock estilo FPS)
        self._definir_trava_mouse(True)

        cores_base = [
            (0, 0, 0),       # 0: Preto
            (255, 255, 255), # 1: Branco
            (255, 50, 40),   # 2: Vermelho
            (40, 210, 80),   # 3: Verde
            (20, 130, 255),  # 4: Azul
            (255, 210, 0),   # 5: Amarelo
            (50, 220, 255),  # 6: Ciano
            (190, 70, 240),  # 7: Magenta
        ]

        self.paleta_256 = [(0, 0, 0)] * 256
        for cor_id in range(8):
            r_base, g_base, b_base = cores_base[cor_id]
            for nivel_luz in range(32):
                fator = nivel_luz / 31.0
                r = int(r_base * fator)
                g = int(g_base * fator)
                b = int(b_base * fator)
                byte_vram = (nivel_luz << 3) | cor_id
                self.paleta_256[byte_vram] = (r, g, b)

    def _definir_trava_mouse(self, travar):
        self.mouse_travado = travar
        pygame.mouse.set_visible(not travar)
        pygame.event.set_grab(travar)
        if travar:
            pygame.mouse.get_rel()  # Zera acúmulo anterior

    def processar_eventos(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.aberta = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self._definir_trava_mouse(False)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if not self.mouse_travado:
                    self._definir_trava_mouse(True)

        if not self.aberta:
            return

        # 1. Leitura contínua do teclado (Zero atraso -> bitmask em 0x18000)
        teclas = pygame.key.get_pressed()
        mask_teclas = 0
        if teclas[pygame.K_w] or teclas[pygame.K_UP]:    mask_teclas |= 1
        if teclas[pygame.K_s] or teclas[pygame.K_DOWN]:  mask_teclas |= 2
        if teclas[pygame.K_a] or teclas[pygame.K_LEFT]:  mask_teclas |= 4
        if teclas[pygame.K_d] or teclas[pygame.K_RIGHT]: mask_teclas |= 8
        if teclas[pygame.K_q]:                           mask_teclas |= 16
        if teclas[pygame.K_e]:                           mask_teclas |= 32
        self.ram[self.porta_teclado] = mask_teclas

        # 2. Leitura relativa do mouse travado (acumula em 0x18001 e 0x18002)
        if self.mouse_travado:
            dx, dy = pygame.mouse.get_rel()
            self.ram[self.porta_teclado + 1] += dx
            self.ram[self.porta_teclado + 2] += dy

    def atualizar_tela(self):
        if not self.aberta:
            return

        self.processar_eventos()
        if not self.aberta:
            return

        total = self.largura * self.altura
        dados_vram = (self.ram[self.vram_inicio : self.vram_inicio + total] & 0xFF).astype(np.uint8).tobytes()

        surf = pygame.image.frombuffer(dados_vram, (self.largura, self.altura), "P")
        surf.set_palette(self.paleta_256)

        frame_escalado = pygame.transform.scale(surf, self.janela.get_size())
        self.janela.blit(frame_escalado, (0, 0))
        pygame.display.flip()

        # Limita suavemente a 60 FPS para movimento uniforme e calcula taxa real
        self.clock.tick(60)
        self.frames += 1
        agora = time.time()
        decorrido = agora - self.ultimo_tempo
        if decorrido >= 0.5:
            self.fps_atual = self.frames / decorrido
            status_mouse = "Mouse Travado (ESC solta)" if self.mouse_travado else "Clique p/ Travar Mouse"
            pygame.display.set_caption(
                f"PC Virtual 32-Bit | FPS: {self.fps_atual:.1f} | {status_mouse}"
            )
            self.frames = 0
            self.ultimo_tempo = agora

    def manter_aberta(self):
        while self.aberta:
            self.atualizar_tela()
        pygame.quit()
