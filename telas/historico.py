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


class TelaHistorico(Tela):
    titulo = "Meu desempenho"

    def __init__(self, app: App):
        super().__init__(app)
        self.btn_quiz = Botao(grupo_centralizado([240], 360)[0], "Fazer um quiz", "azul")

    def evento(self, ev: pygame.Event):
        if len(self.app.historico) == 0 and self.btn_quiz.clicou(ev):
            self.app.ir("quiz")

    def desenhar(self, tela: pygame.Surface):
        historico = self.app.historico
        if len(historico) == 0:                          # [1] lista vazia?
            escrever(tela, "Você ainda não fez nenhum quiz.", T_TITULO, _PALETA["titulo"],
                     (LARGURA_JANELA / 2, 300), True, "centro")
            self.btn_quiz.desenhar(tela)
            return
        total_acertos = total_questoes = 0
        recentes = historico[-10:]
        primeiro = len(historico) - len(recentes) + 1
        for k, (acertos, total) in enumerate(recentes):  # [2]
            y = 120 + k * 46
            escrever(tela, f"Quiz {primeiro + k}", 22, _PALETA["texto"], (80, y + 14), True)
            caixa(tela, pygame.Rect(200, y, 600, 28), _PALETA["trilho"], 14)
            if acertos > 0:
                perc = acertos / total
                caixa(tela, pygame.Rect(200, y, max(28, int(600 * perc)), 28),
                      _PALETA["verde"] if perc >= 0.7 else _PALETA["laranja"] if perc >= 0.5 else _PALETA["vermelho"], 14)
            escrever(tela, f"{acertos}/{total}", 22, _PALETA["texto"], (830, y + 14), True)
        for acertos, total in historico:
            total_acertos += acertos
            total_questoes += total
        media = total_acertos / total_questoes * 100
        caixa(tela, pygame.Rect(200, 600, 600, 60), _PALETA["painel"], 16, _PALETA["azul"], 3)
        escrever(tela, f"Aproveitamento geral: {formatar_numero(media, 1)}%", 28, _PALETA["azul_esc"],
                 (500, 630), True, "centro")


# =====================================================================
# PROGRAMA PRINCIPAL
# =====================================================================
