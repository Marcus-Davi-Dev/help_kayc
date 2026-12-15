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


# ---------------------------------------------------------------------
# TELA: MENU PRINCIPAL
# ---------------------------------------------------------------------
ITENS_MENU = [
    ("1", "Teoria", "Conceitos e fórmulas", "teoria", "azul"),
    ("2", "Pitágoras", "Calculadora do teorema", "pitagoras", "verde"),
    ("3", "Trigonometria", "Seno, cosseno, tangente", "trigonometria", "roxo"),
    ("4", "Ângulos notáveis", "30°, 45° e 60°", "tabela", "laranja"),
    ("5", "Ternas pitagóricas", "Explorador de ternas", "ternas", "ciano"),
    ("6", "Quiz", "Fixe o conteúdo", "quiz", "rosa"),
    ("7", "Meu desempenho", "Histórico de acertos", "historico", "indigo"),
    ("0", "Sair", "Encerrar o programa", "sair", "cinza"),
]



class TelaMenu(Tela):
    titulo = "Menu principal"

    def __init__(self, app: App):
        super().__init__(app)
        self.cartoes = []
        for i, item in enumerate(ITENS_MENU):            # [2]
            coluna, linha = i % 4, i // 4
            rect = pygame.Rect(40 + coluna * 235, 160 + linha * 190, 215, 170)
            self.cartoes.append((rect, item))
        self.anim = [0.0] * len(self.cartoes)            # animação de "subir" ao passar o mouse
        self.t0 = agora()                                # início da animação de entrada
        self.anim_perfil = 0.0
        self.cartao_perfil = pygame.Rect(600, 550, 360, 110)

    def evento(self, ev: pygame.Event):
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for rect, item in self.cartoes:
                if rect.collidepoint(ev.pos):            # [1]
                    self.app.ir(item[3])
            if self.cartao_perfil.collidepoint(ev.pos):
                self.app.ir("perfil")
        elif ev.type == pygame.KEYDOWN and ev.unicode:
            for _, item in self.cartoes:
                if ev.unicode == item[0]:                # atalho pelo número
                    self.app.ir(item[3])
            if ev.unicode.lower() == "c":
                self.app.ir("configuracao")
            elif ev.unicode.lower() == "p":
                self.app.ir("perfil")

    def desenhar(self, tela: pygame.Surface):
        escrever(tela, f"Olá, {self.app.nome}!", T_TITULO, _PALETA["titulo"], (40, 102), True)
        escrever(tela, "Escolha uma atividade (ou aperte o número no teclado):",
                 20, _PALETA["cinza"], (40, 132))
        mouse = pygame.mouse.get_pos()
        for i, (rect, (num, titulo, sub, nome, cor)) in enumerate(self.cartoes):
            cor = C(cor)                                 # nome da cor -> RGB do tema atual
            sobre = rect.collidepoint(mouse)
            self.anim[i] = animar(self.anim[i], 1.0 if sobre else 0.0)
            if sobre:
                _estado_cursor["mao"] = True
            a = self.anim[i]
            entrada = andamento(self.t0, 0.35, i * 0.04)         # cartões entram em sequência
            r = pygame.Rect(rect.x, rect.y - int(7 * a) + int(18 * (1 - entrada)), rect.w, rect.h)
            sombra(tela, r, 18, 12, 30 + int(22 * a))
            caixa(tela, r, _PALETA["painel"], 18, lerp_cor(_PALETA["borda_cartao"], cor, a), 3, com_sombra=False)
            pygame.draw.circle(tela, cor, (r.x + 52, r.y + 62), 34)
            desenhar_icone(tela, nome, (r.x + 52, r.y + 62), _PALETA["sobre_cor"])
            pygame.draw.circle(tela, _PALETA["trilho"], (r.right - 28, r.y + 28), 15)       # atalho
            escrever(tela, num, 18, _PALETA["texto"], (r.right - 28, r.y + 28), True, "centro")
            escrever_ajustado(tela, titulo, 22, _PALETA["titulo"], (r.x + 18, r.y + 122), r.w - 36, True)
            escrever_ajustado(tela, sub, 16, _PALETA["cinza"], (r.x + 18, r.y + 148), r.w - 36)
        caixa(tela, pygame.Rect(40, 550, 540, 110), _PALETA["dica_fundo"], 18, _PALETA["laranja"])
        escrever(tela, "Dica: SOH - CAH - TOA", 24, _PALETA["titulo"], (64, 584), True)
        escrever_ajustado(tela, "seno = op/hip  ·  cosseno = adj/hip  ·  tangente = op/adj",
                          17, _PALETA["texto"], (64, 624), 500)

        # cartão do perfil: nome, nível e barra de XP (clicável)
        c = self.cartao_perfil
        sobre = c.collidepoint(mouse)
        self.anim_perfil = animar(self.anim_perfil, 1.0 if sobre else 0.0)
        if sobre:
            _estado_cursor["mao"] = True
        caixa(tela, c, _PALETA["painel"], 18, lerp_cor(_PALETA["borda_cartao"], _PALETA["xp"], self.anim_perfil), 3)
        pygame.draw.circle(tela, _PALETA["xp"], (c.x + 46, c.centery), 28)
        escrever(tela, self.app.nome[:1].upper(), 28, _PALETA["texto_sobre_xp"], (c.x + 46, c.centery), True, "centro")
        escrever_ajustado(tela, self.app.nome, 20, _PALETA["titulo"], (c.x + 90, c.y + 30), 250, True)
        p = progresso.progresso(int(self.app.xp_exibido))
        escrever_ajustado(tela, f"Nível {p.nivel} · {progresso.titulo_do_nivel(p.nivel)}",
                          15, _PALETA["cinza"], (c.x + 90, c.y + 54), 250)
        desenhar_barra_xp(tela, pygame.Rect(c.x + 90, c.y + 72, 250, 20), self.app.xp_exibido)


# ---------------------------------------------------------------------
# TELA: TEORIA (lista de páginas, uma por vez)
# ---------------------------------------------------------------------
