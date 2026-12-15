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


class TelaQuiz(Tela):
    titulo = "Quiz"

    def __init__(self, app: App):
        super().__init__(app)
        self.estado = "config"                           # config | pergunta | final
        n = len(BANCO_QUESTOES)
        x_ini = (LARGURA_JANELA - (n * 80 + (n - 1) * 20)) // 2
        self.btn_qtd = [Botao((x_ini + i * 100, 260, 80, 80), str(i + 1), "azul", tam=32)
                        for i in range(n)]
        r_campo, r_acao = grupo_centralizado([300, 220], 400, altura=ALT_CAMPO)
        self.campo = CampoTexto(r_campo, "Sua resposta", True, 8)
        self.btn_acao = Botao(r_acao, "Responder", "azul")
        r_novo, r_hist, r_menu = grupo_centralizado([190, 190, 190], 540)
        self.btn_novo = Botao(r_novo, "Novo quiz", "azul")                   # ação principal
        self.btn_hist = Botao(r_hist, "Meu desempenho", "cinza", contorno=True)
        self.btn_menu = Botao(r_menu, "Menu", "cinza", contorno=True)
        self.contadas = set()          # índices de questões que JÁ contaram XP/estatística
        self.xp_rodada = 0
        self.subiu_rodada = False
        self.flutuantes = []           # textos "+XP" que sobem e somem
        self.t_msg = -10.0             # quando a mensagem de feedback apareceu
        self.t_erro = -10.0            # quando ocorreu o último erro (balanço do campo)

    def campo_ativo(self):
        if self.estado == "pergunta" and self.status == "respondendo":
            return super().campo_ativo()
        return None

    def iniciar(self, n):
        self.sorteadas = random.sample(BANCO_QUESTOES, n)      # [4] seleção na matriz
        self.i = 0
        self.acertos = 0
        self.contadas = set()
        self.xp_rodada = 0
        self.subiu_rodada = False
        self.flutuantes = []
        self.estado = "pergunta"
        self.nova_questao()

    def nova_questao(self):
        self.tentativa = 1
        self.status = "respondendo"                      # respondendo | acabou
        self.msg, self.msg_cor = "", _PALETA["texto"]
        self.campo.texto = ""
        self.campo.ativo = True
        self.btn_acao.texto = "Responder"

    def responder(self):
        if self.status != "respondendo":                 # [1] questão encerrada: não reavalia
            return
        _, resposta, dica, _ = self.sorteadas[self.i]    # desempacota a linha
        valor, erro = ler_positivo(self.campo.texto, "Sua resposta")
        if erro:                                         # [1] não gasta tentativa
            self.msg, self.msg_cor = erro, "vermelho"
            self.t_msg = self.t_erro = agora()
            return
        if valor is None:
            return
        acertou = False
        if math.isclose(valor, resposta, abs_tol=0.01):
            self.acertos += 1
            acertou = True
            self.msg, self.msg_cor = "Correto! Muito bem!", "verde"
            self.status = "acabou"
        elif self.tentativa == 1:                        # errou na 1ª
            self.tentativa = 2
            self.msg, self.msg_cor = f"Quase! Dica: {dica}", "laranja"
            self.campo.texto = ""
        else:                                            # errou na 2ª
            self.msg = f"Resposta correta: {formatar_numero(resposta)}"
            self.msg_cor = "vermelho"
            self.status = "acabou"
        self.t_msg = agora()
        if self.msg_cor != "verde":
            self.t_erro = self.t_msg                     # campo "balança" ao errar
        if self.status == "acabou":
            self.campo.ativo = False
            self.concluir_questao(acertou)
            ultima = self.i == len(self.sorteadas) - 1
            self.btn_acao.texto = "Ver resultado" if ultima else "Próxima questão"

    def concluir_questao(self, acertou: bool):
        """[5] Registra a resposta no perfil (contadores + XP) UMA única vez por questão."""
        if self.i in self.contadas:                      # [1] segunda barreira contra XP duplicado
            return
        self.contadas.add(self.i)
        dificuldade = self.sorteadas[self.i][3]
        r = progresso.registrar_resposta(self.app.dados, acertou, dificuldade, self.tentativa)
        self.xp_rodada += r.xp_ganho
        if acertou:
            self.msg += f"  +{r.xp_ganho} XP"
            self.flutuantes.append((f"+{r.xp_ganho} XP", agora()))
        if r.subiu:                                      # subiu de nível: celebra
            self.subiu_rodada = True
            self.app.mostrar_nivel(r.nivel_depois)
        self.app.agendar_salvamento()                    # grava logo depois, sem escrever a cada quadro

    def deslocamento_erro(self):
        """[5] Balanço horizontal do campo de resposta (amortecido) após um erro."""
        t = agora() - self.t_erro
        if t >= 0.4:
            return 0
        _estado_cursor["animando"] = True
        return int(10 * math.sin(t * 50) * (1 - t / 0.4))

    def avancar(self):
        self.i += 1
        if self.i >= len(self.sorteadas):
            self.estado = "final"
            self.app.historico.append([self.acertos, len(self.sorteadas)])   # [4]
            self.app.salvar()
        else:
            self.nova_questao()

    def evento(self, ev: pygame.Event):
        if self.estado == "config":
            for i, b in enumerate(self.btn_qtd):
                if b.clicou(ev):
                    self.iniciar(i + 1)
        elif self.estado == "pergunta":
            if self.status == "respondendo":
                self.campo.evento(ev)
            if self.btn_acao.clicou(ev) or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_RETURN):
                if self.status == "respondendo":
                    self.responder()
                else:
                    self.avancar()
        else:
            if self.btn_novo.clicou(ev):
                self.estado = "config"
            elif self.btn_hist.clicou(ev):
                self.app.ir("historico")
            elif self.btn_menu.clicou(ev):
                self.app.ir("menu")

    def desenhar(self, tela: pygame.Surface):
        if self.estado == "config":
            escrever(tela, "Quantas questões você quer responder?", T_TITULO, _PALETA["titulo"],
                     (LARGURA_JANELA / 2, 190), True, "centro")
            escrever(tela, f"Escolha de 1 a {len(BANCO_QUESTOES)}. Você tem 2 tentativas por questão.",
                     20, _PALETA["cinza"], (LARGURA_JANELA / 2, 225), False, "centro")
            for b in self.btn_qtd:
                b.desenhar(tela)
        elif self.estado == "pergunta":
            self.desenhar_pergunta(tela)
        else:
            self.desenhar_final(tela)

    def desenhar_pergunta(self, tela: pygame.Surface):
        enunciado, _, _, nivel = self.sorteadas[self.i]
        n = len(self.sorteadas)
        escrever(tela, f"Questão {self.i + 1} de {n}", 24, _PALETA["titulo"], (80, 106), True)
        caixa(tela, pygame.Rect(740, 90, 180, 34), COR_NIVEL[nivel], 17)
        escrever(tela, nivel, 18, _PALETA["sobre_cor"], (830, 107), True, "centro")
        caixa(tela, pygame.Rect(80, 134, 840, 10), _PALETA["trilho"], 5)
        caixa(tela, pygame.Rect(80, 134, int(840 * (self.i + (self.status == "acabou")) / n), 10),
              _PALETA["azul"], 5)

        caixa(tela, pygame.Rect(80, 175, 840, 170), _PALETA["painel"], 18)
        for k, l in enumerate(quebrar_texto(enunciado, fonte(30, True), 780)):
            escrever(tela, l, 30, _PALETA["texto"], (110, 205 + k * 42), True, "topo")

        # mini barra de XP (sobe em tempo real quando a resposta está certa)
        escrever(tela, f"Nv {progresso.nivel_do_xp(int(self.app.xp_exibido))}", 18, _PALETA["titulo"], (330, 106), True)
        desenhar_barra_xp(tela, pygame.Rect(384, 96, 300, 20), self.app.xp_exibido)

        desloc = self.deslocamento_erro()
        self.campo.rect.x += desloc
        self.campo.desenhar(tela)
        self.campo.rect.x -= desloc
        self.btn_acao.desenhar(tela)
        escrever(tela, f"Tentativa {self.tentativa} de 2", 18, _PALETA["cinza"], (920, 424), False, "dir")

        for texto, t0 in list(self.flutuantes):          # "+XP" flutuante
            t = (agora() - t0) / 1.2
            if t >= 1:
                self.flutuantes.remove((texto, t0))
                continue
            _estado_cursor["animando"] = True
            cor = lerp_cor(_PALETA["xp"], _PALETA["bg"], round((t ** 2) * 8) / 8)
            escrever(tela, texto, 28, cor, (830, 432 - 56 * suave_saida(t)), True, "centro")

        if self.msg:                                     # [1] feedback com entrada suave
            p = round(andamento(self.t_msg, 0.28) * 6) / 6
            tipo = "ok" if self.msg_cor == "verde" else "alerta" if self.msg_cor == "laranja" else "erro"
            cor = lerp_cor(_PALETA["bg"], self.msg_cor, p)
            dy = int((1 - p) * 16)
            caixa(tela, pygame.Rect(80, 466 + dy, 840, 84), lerp_cor(_PALETA["bg"], lerp_cor(_PALETA["painel"], self.msg_cor, 0.10), p),
                  14, cor, 3, com_sombra=False)
            icone_status(tela, tipo, (124, 508 + dy), cor, 24)
            t_anel = agora() - self.t_msg
            if tipo == "ok" and t_anel < 0.6:            # anel que se expande no acerto
                _estado_cursor["animando"] = True
                pygame.draw.circle(tela, lerp_cor(_PALETA["verde"], _PALETA["bg"], round(t_anel / 0.6 * 8) / 8),
                                   (124, 508), int(24 + 70 * suave_saida(t_anel / 0.6)), 3)
            linhas = quebrar_texto(self.msg, fonte(26, True), 730)
            y0 = 508 + dy - len(linhas) * 34 / 2
            for k, l in enumerate(linhas):
                escrever(tela, l, 26, cor, (170, y0 + k * 34), True, "topo")

    def desenhar_final(self, tela: pygame.Surface):
        total = len(self.sorteadas)
        msg, cor = classificar_desempenho(self.acertos, total)
        escrever(tela, "Resultado do quiz", T_TITULO, _PALETA["titulo"], (LARGURA_JANELA / 2, 150), True, "centro")
        escrever(tela, f"{self.acertos} de {total}", 80, cor, (LARGURA_JANELA / 2, 250), True, "centro")
        escrever(tela, "questões corretas", 22, _PALETA["cinza"], (LARGURA_JANELA / 2, 310), False, "centro")
        caixa(tela, pygame.Rect(200, 350, 600, 18), _PALETA["trilho"], 9)
        caixa(tela, pygame.Rect(200, 350, int(600 * self.acertos / total), 18), cor, 9)
        escrever(tela, msg, 26, cor, (LARGURA_JANELA / 2, 408), True, "centro")
        p = progresso.progresso(int(self.app.xp_exibido))
        escrever(tela, f"+{self.xp_rodada} XP nesta rodada   ·   Nível {p.nivel}", 22, _PALETA["titulo"],
                 (LARGURA_JANELA / 2, 454), True, "centro")
        desenhar_barra_xp(tela, pygame.Rect(200, 478, 600, 22), self.app.xp_exibido)
        if self.subiu_rodada:
            escrever(tela, "Você subiu de nível!", 18, _PALETA["laranja"], (LARGURA_JANELA / 2, 520), True, "centro")
        for b in (self.btn_novo, self.btn_hist, self.btn_menu):
            b.desenhar(tela)


# ---------------------------------------------------------------------
# TELA: HISTÓRICO DE DESEMPENHO
# ---------------------------------------------------------------------
