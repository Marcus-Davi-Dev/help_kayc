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


class TelaCalculadora(Tela):
    """[5] Base das duas calculadoras: abas de modo + campos + resultado + desenho."""
    MODOS = []        # lista de (nome_da_aba, [rótulos dos campos])

    def __init__(self, app: App):
        super().__init__(app)
        n = len(self.MODOS)
        larg = (LARGURA_JANELA - 80 - (n - 1) * 12) // n
        self.abas = [Botao((40 + i * (larg + 12), 84, larg, 44), nome, tam=19)
                     for i, (nome, _) in enumerate(self.MODOS)]
        self.selecionar(0)

    def selecionar(self, i: int):
        self.modo = i
        rotulos = self.MODOS[i][1]
        self.campos = [CampoTexto((40, 190 + k * 74, 440, ALT_CAMPO), r, dica="ex.: 4,5")
                       for k, r in enumerate(rotulos)]
        self.campos[0].ativo = True
        self.y_btn = 190 + len(rotulos) * 74
        r_calc, r_limpar = grupo_centralizado([200, 140], self.y_btn, x0=40, area=440)   # centralizado na coluna
        self.btn_calc = Botao(r_calc, "Calcular", "azul")
        self.btn_limpar = Botao(r_limpar, "Limpar", "cinza", contorno=True)
        self.res = None
        self.erro = ""

    def calcular(self):
        valores = []
        for campo in self.campos:                        # [2]
            valor, erro = ler_positivo(campo.texto, campo.rotulo)
            if erro:                                     # [1]
                self.erro, self.res = erro, None
                return
            valores.append(valor)
        self.res, self.erro = self.processar(self.modo, valores)
        if self.app.modo_toque:                          # [1] libera a tela do teclado
            for campo in self.campos:
                campo.ativo = False

    def processar(self, modo, v):
        raise NotImplementedError

    def evento(self, ev: pygame.Event):
        for i, aba in enumerate(self.abas):
            if aba.clicou(ev):
                self.selecionar(i)
                return
        for campo in self.campos:
            campo.evento(ev)
        if self.btn_calc.clicou(ev):
            self.calcular()
        elif self.btn_limpar.clicou(ev):
            self.selecionar(self.modo)
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_RETURN:
                self.calcular()
            elif ev.key == pygame.K_TAB:
                alternar_foco(self.campos)

    def desenhar(self, tela: pygame.Surface):
        for i, aba in enumerate(self.abas):
            sel = i == self.modo
            aba.cor = _PALETA["azul"] if sel else _PALETA["borda_forte"]
            aba.cor_texto = _PALETA["sobre_cor"] if sel else _PALETA["texto"]
            aba.contorno = not sel                       # abas inativas ficam "vazadas"
            aba.desenhar(tela)
        for campo in self.campos:
            campo.desenhar(tela)
        self.btn_calc.desenhar(tela)
        self.btn_limpar.desenhar(tela)

        # painel de resultados (com faixa colorida: verde = ok, vermelho = erro)
        y = self.y_btn + 64
        painel = pygame.Rect(40, y, 440, 680 - y)
        caixa(tela, painel, _PALETA["painel"], RAIO_CARTAO)
        acento = _PALETA["vermelho"] if self.erro else _PALETA["verde"] if self.res else _PALETA["borda_forte"]
        pygame.draw.rect(tela, acento, (painel.x, painel.y + 12, 6, painel.h - 24), border_radius=3)
        if self.erro:                                    # [1]
            icone_status(tela, "alerta", (painel.x + 40, painel.y + 42), _PALETA["vermelho"])
            for i, l in enumerate(quebrar_texto(self.erro, fonte(22, True), 360)):
                escrever(tela, l, 22, _PALETA["vermelho"], (painel.x + 72, painel.y + 32 + i * 28), True)
        elif self.res:
            for i, (txt, cor, neg) in enumerate(self.res["linhas"]):
                escrever(tela, txt, 21, cor, (painel.x + 26, painel.y + 28 + i * 30), neg)
        else:
            escrever(tela, "O resultado aparece aqui.", 21, _PALETA["cinza"],
                     (painel.x + 26, painel.y + 28))

        # painel do desenho
        area = pygame.Rect(510, 150, 450, 530)
        caixa(tela, area, _PALETA["painel"], RAIO_CARTAO)
        if self.res and self.res.get("tri"):
            desenhar_triangulo(tela, area, **self.res["tri"])
        else:
            escrever(tela, "O triângulo aparece aqui.", 20, _PALETA["cinza"], area.center, False, "centro")


