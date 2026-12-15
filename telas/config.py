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


class TelaConfig(Tela):
    """[5] Configurações: tema, qualidade gráfica, FPS, teclado na tela e tela cheia."""
    titulo = "Configurações"
    OPCOES = [
        ("Tema", "tema", [("Claro", "claro"), ("Escuro", "escuro")],
         "A troca é imediata e fica salva. Também dá para trocar pelo botão do cabeçalho."),
        ("Qualidade gráfica", "qualidade", [("Baixa", "baixa"), ("Média", "media"), ("Alta", "alta")],
         "Baixa: sem sombras e transições (poupa bateria). Média: com sombras. Alta: fundo decorado."),
        ("Limite de FPS", "fps", [("30", 30), ("60", 60)],
         "Máximo de quadros por segundo quando algo se move. Parado, o programa descansa."),
        ("Teclado na tela", "teclado", [("Automático", "auto"), ("Sempre", "sempre"), ("Nunca", "nunca")],
         "Automático: liga o teclado numérico na tela em celulares e ao detectar toque."),
        ("Tela cheia", "tela_cheia", [("Não", False), ("Sim", True)],
         "Também pode ser alternada com a tecla F11."),
    ]

    def __init__(self, app: App):
        super().__init__(app)
        self.grupos = []
        for i, (rotulo, chave, itens, descricao) in enumerate(self.OPCOES):
            y = 108 + i * 92
            botoes = [Botao((380 + j * 170, y, 160, 48), nome, "azul", tam=20)
                      for j, (nome, _) in enumerate(itens)]
            if chave == "tema":                          # ícone + rótulo indicam o tema de cada botão
                for botao, (_, valor) in zip(botoes, itens):
                    botao.icone = "sol" if valor == "claro" else "lua"
            self.grupos.append((rotulo, chave, itens, descricao, botoes, y))
        r_nome, r_apagar = grupo_centralizado([280, 280], 566, espaco=24)
        self.btn_nome = Botao(r_nome, "Trocar nome", "cinza", contorno=True)
        self.btn_apagar = Botao(r_apagar, "Apagar histórico", "vermelho", contorno=True)
        self.confirmar_apagar = False

    def evento(self, ev: pygame.Event):
        for _, chave, itens, _, botoes, _ in self.grupos:
            for botao, (_, valor) in zip(botoes, itens):
                if botao.clicou(ev):
                    self.app.mudar_config(chave, valor)
        if self.btn_nome.clicou(ev):
            self.app.ir("nome")
        elif self.btn_apagar.clicou(ev):
            if self.confirmar_apagar:                    # [1] confirmação em dois cliques
                self.app.apagar_historico()
            self.confirmar_apagar = not self.confirmar_apagar
        elif ev.type == pygame.MOUSEBUTTONDOWN:
            self.confirmar_apagar = False

    def desenhar(self, tela: pygame.Surface):
        caixa(tela, pygame.Rect(40, 92, 920, 456), _PALETA["painel"], RAIO_CARTAO)
        cfg = self.app.dados.config
        for rotulo, chave, itens, descricao, botoes, y in self.grupos:   # [2]
            escrever(tela, rotulo, 22, _PALETA["titulo"], (64, y + 16), True)
            for k, linha in enumerate(quebrar_texto(descricao, fonte(15), 290)[:3]):
                escrever(tela, linha, 15, _PALETA["cinza"], (64, y + 42 + k * 18), False, "topo")
            for botao, (_, valor) in zip(botoes, itens):
                escolhido = getattr(cfg, chave) == valor
                botao.cor = _PALETA["azul"] if escolhido else _PALETA["borda_forte"]
                botao.cor_texto = _PALETA["sobre_cor"] if escolhido else _PALETA["texto"]
                botao.contorno = not escolhido
                botao.desenhar(tela)
        self.btn_apagar.texto = ("Toque de novo para confirmar" if self.confirmar_apagar
                                 else "Apagar histórico")
        self.btn_nome.desenhar(tela)
        self.btn_apagar.desenhar(tela)
        for k, linha in enumerate(quebrar_texto(
                f"Seus dados são salvos em: {self.app.caminho_dados}", fonte(15), 900)):
            escrever(tela, linha, 15, _PALETA["cinza"], (LARGURA_JANELA / 2, 626 + k * 18), False, "centro")
        escrever(tela, "Pythagora  ·  Aprenda. Resolva. Evolua.", 15, _PALETA["azul_esc"],
                 (LARGURA_JANELA / 2, 676), True, "centro")

