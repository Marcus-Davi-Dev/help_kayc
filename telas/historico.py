# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import TYPE_CHECKING
import pygame

from logica import formatar_numero
from util_desenho import LARGURA_JANELA, T_TITULO, _PALETA, caixa, escrever, grupo_centralizado
from componentes import Botao
from telas.base import Tela

if TYPE_CHECKING:
    from main import App


class TelaHistorico(Tela):
    titulo = "Meu desempenho"

    def __init__(self, app: App):
        super().__init__(app)
        self.btn_quiz = Botao(grupo_centralizado([240], 360)[0], "Fazer um quiz", "azul")

    def evento(self, ev: pygame.event.Event):
        if len(self.app.historico) == 0 and self.btn_quiz.clicou(ev):
            self.app.ir("quiz")

    def desenhar(self, tela: pygame.Surface):
        historico = self.app.historico
        if len(historico) == 0:
            escrever(tela, "Você ainda não fez nenhum quiz.", T_TITULO, _PALETA["titulo"],
                     (LARGURA_JANELA / 2, 300), True, "centro")
            self.btn_quiz.desenhar(tela)
            return
        total_acertos = total_questoes = 0
        recentes = historico[-10:]
        primeiro = len(historico) - len(recentes) + 1
        for k, (acertos, total) in enumerate(recentes):
            y = 120 + k * 46
            escrever(tela, f"Quiz {primeiro + k}", 22, _PALETA["texto"], (80, y + 14), True)
            caixa(tela, pygame.Rect(200, y, 600, 28), _PALETA["trilho"], 14)
            if total > 0 and acertos > 0:
                perc = min(1.0, acertos / total)
                caixa(tela, pygame.Rect(200, y, max(28, int(600 * perc)), 28),
                      _PALETA["verde"] if perc >= 0.7 else _PALETA["laranja"] if perc >= 0.5 else _PALETA["vermelho"], 14)
            escrever(tela, f"{acertos}/{total}", 22, _PALETA["texto"], (830, y + 14), True)
        for acertos, total in historico:
            if total > 0:
                total_acertos += acertos
                total_questoes += total
        media = (total_acertos / total_questoes * 100) if total_questoes > 0 else 0.0
        caixa(tela, pygame.Rect(200, 600, 600, 60), _PALETA["painel"], 16, _PALETA["azul"], 3)
        escrever(tela, f"Aproveitamento geral: {formatar_numero(media, 1)}%", 28, _PALETA["azul_esc"],
                 (500, 630), True, "centro")