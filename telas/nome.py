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


class TelaNome(Tela):
    """[5] Tela inicial do Pythagora: logotipo, lema e entrada do nome, em composição centralizada."""
    titulo = "Pythagora"

    def __init__(self, app: App):
        super().__init__(app)
        x_campo = (LARGURA_JANELA - 360) // 2
        self.campo = CampoTexto((x_campo, 372, 360, ALT_CAMPO), "Como podemos te chamar?", False, 20,
                                dica="Seu nome")
        self.campo.ativo = True
        self.botao = Botao(grupo_centralizado([220], 450)[0], "Começar", "azul", tam=24)
        if app.dados.nome:                               # [1] troca de nome: já vem preenchido
            self.campo.texto = app.dados.nome

    def confirmar(self):
        nome = self.campo.texto.strip().title()          # [3] .strip() e .title()
        self.app.nome = nome if nome != "" else "Estudante"   # [1]
        self.app.salvar()
        self.app.ir("menu")

    def evento(self, ev: pygame.Event):
        self.campo.evento(ev)
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_RETURN:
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


