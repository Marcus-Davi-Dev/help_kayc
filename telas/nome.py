# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import TYPE_CHECKING
import pygame

import configuracao
from util_desenho import (
    ALT_CAMPO, LARGURA_JANELA, _PALETA, desenhar_logo, escrever,
    escrever_espacado, grupo_centralizado,
)
from componentes import Botao, CampoTexto
from telas.base import Tela

if TYPE_CHECKING:
    from main import App


class TelaNome(Tela):
    """[5] Tela inicial do Pythagora: logotipo, lema e entrada do nome, em composição centralizada."""
    titulo = "Pythagora"

    def __init__(self, app: App):
        super().__init__(app)
        x_campo = (LARGURA_JANELA - 360) // 2
        self.campo = CampoTexto((x_campo, 372, 360, ALT_CAMPO), "Como podemos te chamar?", False,
                                configuracao.TAMANHO_MAX_NOME, dica="Seu nome")
        self.campo.ativo = True
        self.botao = Botao(grupo_centralizado([220], 450)[0], "Começar", "azul", tam=24)
        if app.dados.nome:
            self.campo.texto = app.dados.nome

    def confirmar(self):
        nome = self.campo.texto.strip().title()[:configuracao.TAMANHO_MAX_NOME]
        self.app.nome = nome if nome != "" else "Estudante"
        self.app.salvar()
        self.app.ir("menu")

    def evento(self, ev: pygame.event.Event):
        self.campo.evento(ev)
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.confirmar()
        elif self.botao.clicou(ev):
            self.confirmar()

    def desenhar(self, tela: pygame.Surface):
        centro = LARGURA_JANELA / 2
        desenhar_logo(tela, centro, 86, 1.7)
        escrever_espacado(tela, "PYTHAGORA", 46, _PALETA["titulo"], (centro, 268), 5, True)
        escrever(tela, "Aprenda. Resolva. Evolua.", 24, _PALETA["azul_esc"], (centro, 312), False, "centro")
        self.campo.desenhar(tela)
        self.botao.desenhar(tela)
        pygame.draw.line(tela, _PALETA["borda_suave"], (0, 566), (LARGURA_JANELA, 566), 1)
        escrever_espacado(tela, "MATEMÁTICA · LÓGICA · DESAFIOS", 18, _PALETA["texto"], (centro, 604), 2)