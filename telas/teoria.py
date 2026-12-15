# -*- coding: utf-8 -*-
from __future__ import annotations

import math
from typing import TYPE_CHECKING
import pygame

from util_desenho import (
    PAGINAS_TEORIA, RAIO_CARTAO, _PALETA, caixa, desenhar_blocos,
    desenhar_quadrados, desenhar_triangulo, escrever, grupo_centralizado,
)
from componentes import Botao
from telas.base import Tela

if TYPE_CHECKING:
    from main import App


class TelaTeoria(Tela):
    titulo = "Teoria"

    def __init__(self, app: App):
        super().__init__(app)
        self.pagina = 0
        larg_pontos = (len(PAGINAS_TEORIA) - 1) * 24 + 14      # os pontinhos ficam entre os botões
        r_ant, r_prox = grupo_centralizado([150, 150], 628, espaco=larg_pontos + 48)
        self.btn_ant = Botao(r_ant, "← Anterior", "cinza", contorno=True)
        self.btn_prox = Botao(r_prox, "Próxima →", "azul")
        self.mudar(0)

    def mudar(self, passo: int):
        self.pagina = max(0, min(len(PAGINAS_TEORIA) - 1, self.pagina + passo))
        self.btn_ant.ativo = self.pagina > 0
        self.btn_prox.ativo = self.pagina < len(PAGINAS_TEORIA) - 1

    def evento(self, ev: pygame.event.Event):
        if self.btn_ant.clicou(ev):
            self.mudar(-1)
        elif self.btn_prox.clicou(ev):
            self.mudar(1)
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_LEFT:
                self.mudar(-1)
            elif ev.key in (pygame.K_RIGHT, pygame.K_RETURN, pygame.K_KP_ENTER):
                self.mudar(1)

    def desenhar(self, tela: pygame.Surface):
        pag = PAGINAS_TEORIA[self.pagina]
        escrever(tela, f"Página {self.pagina + 1} de {len(PAGINAS_TEORIA)}", 18, _PALETA["cinza"], (40, 92))
        escrever(tela, pag["titulo"], 32, _PALETA["titulo"], (40, 124), True)
        desenhar_blocos(tela, pag["blocos"], 40, 170, 440)

        area = pygame.Rect(510, 90, 450, 520)
        caixa(tela, area, _PALETA["painel"], RAIO_CARTAO)
        visual = pag["visual"]
        if visual == "triangulo":                        # [1]
            desenhar_triangulo(tela, area, 3, 4, "cateto", "cateto", "hipotenusa")
        elif visual == "quadrados":
            desenhar_quadrados(tela, area)
        elif visual == "razoes":
            desenhar_triangulo(tela, area, 3, 4, "oposto", "adjacente", "hipotenusa",
                               theta=36.87, rot_theta="θ")
        else:
            ang = 35
            desenhar_triangulo(tela, area, math.sin(math.radians(ang)),
                               math.cos(math.radians(ang)), "sen θ", "cos θ", "1",
                               theta=ang, rot_theta="θ")

        self.btn_ant.desenhar(tela)
        self.btn_prox.desenhar(tela)
        for i in range(len(PAGINAS_TEORIA)):             # [2] bolinhas de página
            cor = _PALETA["azul"] if i == self.pagina else _PALETA["borda_forte"]
            pygame.draw.circle(tela, cor, (500 - 12 * (len(PAGINAS_TEORIA) - 1) + i * 24, 652), 7)