# -*- coding: utf-8 -*-
import math
import random
import pygame

import configuracao
import logica
import progresso
import tema
from logica import (BANCO_QUESTOES, calcular_cateto, calcular_hipotenusa, calcular_razoes,
                    eh_triangulo_retangulo, formatar_numero, gerar_ternas_pitagoricas,
                    lados_por_angulo, ler_positivo, tabela_angulos_notaveis)
from util_desenho import *
from util_desenho import _PALETA, _estado_cursor
from componentes import Botao, CampoTexto, alternar_foco
from telas.base import Tela


class TelaTernas(Tela):
    titulo = "Ternas pitagóricas"
    Y_TAB, ALT_LIN = 220, 40

    def __init__(self, app: App):
        super().__init__(app)
        self.limite = 20
        self.sel = 0
        self.scroll = 0
        self.arrasto = None      # (y inicial, rolagem inicial) durante um toque/arrasto
        self.moveu = False
        # grupo [-10][-1][ valor ][+1][+10] centralizado na coluna da tabela (x 40..500)
        r = grupo_centralizado([62, 62, 92, 62, 62], 108, altura=44, x0=40, area=460, espaco=10)
        self.rect_valor = r[2]
        self.passos = [Botao(r[k], t, "azul", tam=20, contorno=True)
                       for k, t in zip((0, 1, 3, 4), ["-10", "-1", "+1", "+10"])]
        self.gerar()

    @property
    def visiveis(self):
        return (680 - self.Y_TAB) // self.ALT_LIN

    def gerar(self):
        self.limite = max(5, min(100, self.limite))
        self.ternas = gerar_ternas_pitagoricas(self.limite)   # [4] matriz Nx3
        self.sel = min(self.sel, len(self.ternas) - 1)
        self.ajustar_scroll()

    def ajustar_scroll(self):
        if self.sel < self.scroll:                       # [1]
            self.scroll = self.sel
        elif self.sel >= self.scroll + self.visiveis:
            self.scroll = self.sel - self.visiveis + 1
        self.scroll = max(0, min(self.scroll, max(0, len(self.ternas) - self.visiveis)))

    def evento(self, ev: pygame.Event):
        for botao, delta in zip(self.passos, (-10, -1, 1, 10)):
            if botao.clicou(ev):
                self.limite += delta
                self.gerar()
        if ev.type == pygame.MOUSEWHEEL:
            self.scroll -= ev.y * 2
            self.ajustar_scroll_limites()
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            x, y = ev.pos
            if 40 <= x <= 500 and self.Y_TAB <= y < self.Y_TAB + self.visiveis * self.ALT_LIN:
                self.arrasto = (y, self.scroll)          # começa toque/arrasto na tabela
                self.moveu = False
        elif ev.type == pygame.MOUSEMOTION and self.arrasto:
            y0, scroll0 = self.arrasto
            if abs(ev.pos[1] - y0) > 8:                  # [1] passou de um simples toque
                self.moveu = True
            if self.moveu:
                self.scroll = scroll0 - round((ev.pos[1] - y0) / self.ALT_LIN)
                self.ajustar_scroll_limites()
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and self.arrasto:
            if not self.moveu:                           # toque simples = seleciona a linha
                idx = self.scroll + (ev.pos[1] - self.Y_TAB) // self.ALT_LIN
                if 0 <= idx < len(self.ternas):
                    self.sel = idx
            self.arrasto = None
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_DOWN:
                self.sel = min(len(self.ternas) - 1, self.sel + 1)
                self.ajustar_scroll()
            elif ev.key == pygame.K_UP:
                self.sel = max(0, self.sel - 1)
                self.ajustar_scroll()

    def ajustar_scroll_limites(self):
        self.scroll = max(0, min(self.scroll, max(0, len(self.ternas) - self.visiveis)))

    def desenhar(self, tela: pygame.Surface):
        escrever(tela, "Hipotenusa máxima", 22, _PALETA["titulo"], (270, 92), True, "centro")
        for b in self.passos:
            b.desenhar(tela)
        caixa(tela, self.rect_valor, _PALETA["campo"], 10, _PALETA["borda_forte"], 2, com_sombra=False)
        escrever(tela, str(self.limite), 26, _PALETA["azul_esc"], self.rect_valor.center, True, "centro")
        escrever(tela, f"{len(self.ternas)} ternas com hipotenusa ≤ {self.limite}", 18, _PALETA["texto"],
                 (270, 168), False, "centro")

        # tabela com rolagem
        centros = [80, 190, 310, 430]
        caixa(tela, pygame.Rect(40, self.Y_TAB - 36, 460, 34), _PALETA["tabela_cab"], 8)
        for cx, t in zip(centros, ["#", "cateto", "cateto", "hipotenusa"]):
            escrever(tela, t, 18, _PALETA["branco_fixo"], (cx, self.Y_TAB - 19), True, "centro")
        clip = pygame.Rect(40, self.Y_TAB, 460, self.visiveis * self.ALT_LIN)
        tela.set_clip(clip)
        for k in range(self.scroll, min(len(self.ternas), self.scroll + self.visiveis + 1)):
            a, b, c = self.ternas[k]
            y = self.Y_TAB + (k - self.scroll) * self.ALT_LIN
            cor_fundo = _PALETA["sel_linha"] if k == self.sel else (_PALETA["painel"] if k % 2 == 0 else _PALETA["trilho"])
            if k != self.sel and pygame.Rect(40, y, 460, self.ALT_LIN).collidepoint(pygame.mouse.get_pos()):
                cor_fundo = _PALETA["hover_linha"]
                _estado_cursor["mao"] = True
            pygame.draw.rect(tela, cor_fundo, (40, y, 460, self.ALT_LIN))
            for cx, valor in zip(centros, [k + 1, a, b, c]):
                escrever(tela, str(valor), 19, _PALETA["texto"], (cx, y + self.ALT_LIN / 2),
                         k == self.sel, "centro")
        tela.set_clip(None)
        if len(self.ternas) > self.visiveis:             # [1] barra de rolagem
            trilho = pygame.Rect(506, self.Y_TAB, 8, clip.height)
            pygame.draw.rect(tela, _PALETA["trilho"], trilho, border_radius=4)
            prop = self.visiveis / len(self.ternas)
            alt_barra = max(30, clip.height * prop)
            pos = clip.y + (clip.height - alt_barra) * self.scroll / (len(self.ternas) - self.visiveis)
            pygame.draw.rect(tela, _PALETA["cinza"], (506, pos, 8, alt_barra), border_radius=4)

        # painel do triângulo selecionado
        a, b, c = self.ternas[self.sel]
        painel = pygame.Rect(540, 90, 420, 440)
        caixa(tela, painel, _PALETA["painel"], RAIO_CARTAO)
        escrever(tela, f"Terna ({a}, {b}, {c})", 26, _PALETA["titulo"], (painel.centerx, painel.y + 30), True, "centro")
        desenhar_triangulo(tela, pygame.Rect(painel.x, painel.y + 50, painel.w, painel.h - 100),
                           b, a, str(b), str(a), str(c))
        escrever(tela, f"{a}² + {b}² = {a * a} + {b * b} = {c * c} = {c}²", 22, _PALETA["verde"],
                 (painel.centerx, painel.bottom - 28), True, "centro")
        if [3, 4, 5] in self.ternas and [6, 8, 10] in self.ternas:     # [1] + [4]
            caixa(tela, pygame.Rect(540, 550, 420, 120), _PALETA["dica_fundo"], 16, _PALETA["laranja"])
            for i, l in enumerate(quebrar_texto(
                    "Curiosidade: (6, 8, 10) é o dobro de (3, 4, 5). Múltiplos de uma "
                    "terna também são ternas!", fonte(20), 380)):
                escrever(tela, l, 20, _PALETA["texto"], (560, 575 + i * 28), False, "topo")


# ---------------------------------------------------------------------
# TELA: QUIZ
# ---------------------------------------------------------------------
