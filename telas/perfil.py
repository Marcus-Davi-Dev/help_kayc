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


class TelaPerfil(Tela):
    """[5] Perfil do jogador: nome/apelido, nível, barra de XP e estatísticas (salvos em disco)."""
    titulo = "Perfil do jogador"
    CORES_ESTAT = ["azul", "verde", "laranja", "roxo"]

    def __init__(self, app: App):
        super().__init__(app)
        self.t0 = agora()
        self.campo = CampoTexto((190, 148, 260, ALT_CAMPO), "Nome ou apelido", False, 20, dica="Seu nome")
        self.campo.texto = app.dados.nome
        self.btn_salvar = Botao((462, 148, 110, ALT_BOTAO), "Salvar", "azul")
        self.aviso, self.aviso_cor, self.t_aviso = "", "texto", -10.0

    def salvar_nome(self):
        nome = self.campo.texto.strip()
        if nome == "":                                   # [1]
            self.aviso, self.aviso_cor = "Digite um nome ou apelido.", "vermelho"
        else:
            self.app.nome = nome
            self.app.salvar()
            self.aviso, self.aviso_cor = "Nome salvo!", "verde"
        self.t_aviso = agora()

    def evento(self, ev: pygame.Event):
        self.campo.evento(ev)
        if self.btn_salvar.clicou(ev):
            self.salvar_nome()
        elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_RETURN and self.campo.ativo:
            self.salvar_nome()

    def estatisticas(self):
        d = self.app.dados
        taxa = d.acertos / d.respondidas * 100 if d.respondidas else 0
        return [("Questões respondidas", d.respondidas, ""), ("Acertos", d.acertos, ""),
                ("Taxa de acerto", taxa, "%"), ("Quizzes concluídos", len(d.historico), "")]

    def desenhar(self, tela: pygame.Surface):
        d = self.app.dados
        xp = self.app.xp_exibido
        p = progresso.progresso(int(xp))

        # --- painel do jogador -------------------------------------------------
        caixa(tela, pygame.Rect(40, 92, 560, 250), _PALETA["painel"], RAIO_CARTAO)
        pygame.draw.circle(tela, _PALETA["xp"], (110, 172), 44)
        escrever(tela, (d.nome or "?")[:1].upper(), 46, _PALETA["texto_sobre_xp"], (110, 172), True, "centro")
        pygame.draw.circle(tela, _PALETA["badge"], (144, 210), 17)
        escrever(tela, str(p.nivel), 16, _PALETA["branco_fixo"], (144, 210), True, "centro")
        self.campo.desenhar(tela)
        self.btn_salvar.desenhar(tela)
        t = agora() - self.t_aviso
        if self.aviso and t < 2.5:                       # aviso que desaparece suavemente
            _estado_cursor["animando"] = True
            cor = lerp_cor(self.aviso_cor, _PALETA["painel"], round(max(0.0, (t - 1.8) / 0.7) * 6) / 6)
            escrever(tela, self.aviso, 17, cor, (192, 216), True)
        r = escrever(tela, f"Nível {p.nivel}", 32, _PALETA["titulo"], (190, 252), True)
        escrever(tela, "· " + progresso.titulo_do_nivel(p.nivel), 22, _PALETA["cinza"], (r.right + 12, 254))
        desenhar_barra_xp(tela, pygame.Rect(64, 284, 512, 26), xp)
        if p.xp_necessario:
            faltam = progresso.xp_para_nivel(p.nivel + 1) - int(xp)
            escrever(tela, f"Faltam {faltam} XP para o nível {p.nivel + 1}", 17, _PALETA["cinza"], (64, 326))
        else:
            escrever(tela, "Você chegou ao nível máximo!", 17, _PALETA["cinza"], (64, 326))

        # --- estatísticas (contagem animada na entrada) ------------------------
        caixa(tela, pygame.Rect(40, 360, 560, 300), _PALETA["painel"], RAIO_CARTAO)
        escrever(tela, "Estatísticas", 22, _PALETA["titulo"], (64, 386), True)
        for i, (rotulo, valor, sufixo) in enumerate(self.estatisticas()):
            x, y = 64 + (i % 2) * 272, 410 + (i // 2) * 126
            caixa(tela, pygame.Rect(x, y, 240, 108), _PALETA["painel_sutil"], 14, com_sombra=False)
            mostrado = valor * andamento(self.t0, 0.7, 0.08 * i)
            texto = f"{int(mostrado)}{sufixo}" if valor or sufixo == "" else "—"
            if sufixo == "%" and not d.respondidas:
                texto = "—"
            escrever(tela, texto, 40, self.CORES_ESTAT[i], (x + 20, y + 44), True)
            escrever(tela, rotulo, 17, _PALETA["cinza"], (x + 20, y + 84))

        # --- como ganhar XP + próximos níveis ----------------------------------
        caixa(tela, pygame.Rect(620, 92, 340, 568), _PALETA["painel"], RAIO_CARTAO)
        escrever(tela, "Como ganhar XP", 22, _PALETA["titulo"], (644, 118), True)
        for k, (nivel, cor) in enumerate((("Fácil", _PALETA["verde"]), ("Médio", _PALETA["laranja"]), ("Difícil", _PALETA["vermelho"]))):
            y = 160 + k * 36
            pygame.draw.circle(tela, cor, (652, y), 7)
            escrever(tela, f"Questão {nivel.lower()}", 19, _PALETA["texto"], (670, y))
            escrever(tela, f"+{progresso.xp_da_resposta(nivel)} XP", 19, _PALETA["titulo"], (936, y), True, "dir")
        for k, linha in enumerate(quebrar_texto(
                "Acertar na 2ª tentativa vale metade. Cada questão conta XP uma única vez.", fonte(17), 296)):
            escrever(tela, linha, 17, _PALETA["cinza"], (644, 274 + k * 22), False, "topo")
        pygame.draw.line(tela, _PALETA["divisoria"], (644, 340), (936, 340), 2)
        escrever(tela, "Próximos níveis", 22, _PALETA["titulo"], (644, 372), True)
        for k, n in enumerate(range(p.nivel + 1, min(p.nivel + 5, progresso.NIVEL_MAXIMO + 1))):
            y = 416 + k * 56
            escrever(tela, f"Nível {n}", 20, _PALETA["texto"], (644, y), True)
            escrever(tela, f"{progresso.xp_para_nivel(n)} XP", 20, _PALETA["xp"], (936, y), True, "dir")
            escrever(tela, progresso.titulo_do_nivel(n), 15, _PALETA["cinza"], (644, y + 22))


