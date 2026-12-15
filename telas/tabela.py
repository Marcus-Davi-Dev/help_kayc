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


class TelaTabela(Tela):
    titulo = "Ângulos notáveis"

    def desenhar(self, tela: pygame.Surface):
        matriz = tabela_angulos_notaveis()               # [4] matriz 3x4
        cabecalho = ["Ângulo", "seno", "cosseno", "tangente"]
        x0, y0, larg_col, alt_lin = 120, 86, 190, 46
        caixa(tela, pygame.Rect(x0, y0, larg_col * 4, alt_lin), _PALETA["tabela_cab"], 10)
        for j, titulo in enumerate(cabecalho):           # [2]
            escrever(tela, titulo, 22, _PALETA["branco_fixo"], (x0 + j * larg_col + larg_col / 2,
                                                y0 + alt_lin / 2), True, "centro")
        for i, linha in enumerate(matriz):               # [2] linhas
            y = y0 + (i + 1) * alt_lin
            pygame.draw.rect(tela, _PALETA["painel"] if i % 2 == 0 else _PALETA["trilho"],
                             (x0, y, larg_col * 4, alt_lin))
            for j, valor in enumerate(linha):            # [2] colunas
                txt = f"{valor}°" if j == 0 else formatar_numero(valor, 4)   # [1]
                escrever(tela, txt, 22, _PALETA["texto"], (x0 + j * larg_col + larg_col / 2,
                                                y + alt_lin / 2), j == 0, "centro")
        pygame.draw.rect(tela, _PALETA["borda_forte"],
                         (x0, y0, larg_col * 4, alt_lin * 4), 2, border_radius=10)

        # um triângulo de hipotenusa 1 para cada ângulo
        for i, linha in enumerate(matriz):
            ang, seno, cosseno, _ = linha
            cartao = pygame.Rect(60 + i * 300, 290, 280, 270)
            caixa(tela, cartao, _PALETA["painel"], RAIO_CARTAO)
            escrever(tela, f"θ = {ang}°  (hipotenusa = 1)", 19, _PALETA["titulo"],
                     (cartao.centerx, cartao.y + 22), True, "centro")
            desenhar_triangulo(
                tela, pygame.Rect(cartao.x, cartao.y + 36, cartao.w, cartao.h - 36),
                seno, cosseno, formatar_numero(seno, 3), formatar_numero(cosseno, 3),
                "1", theta=ang, rot_theta="", tam_fonte=18, margens=(72, 40, 24, 34))

        for i, l in enumerate(quebrar_texto(
                "Note: sen(30°) = cos(60°) e sen(60°) = cos(30°). "
                "São ângulos complementares!  O cateto oposto vale sen θ (verde) "
                "e o adjacente vale cos θ (azul).", fonte(20), 860)):
            escrever(tela, l, 20, _PALETA["texto"], (60, 590 + i * 28), False, "topo")


# ---------------------------------------------------------------------
# TELA: EXPLORADOR DE TERNAS PITAGÓRICAS
# ---------------------------------------------------------------------
