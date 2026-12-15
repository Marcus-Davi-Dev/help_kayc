# -*- coding: utf-8 -*-
"""
=====================================================================
PYTHAGORA — OBJETO DE APRENDIZAGEM (VERSÃO GRÁFICA / PYGAME)
Teorema de Pitágoras e Trigonometria no Triângulo Retângulo
Disciplina: Matemática | Público: 8º e 9º anos do Ensino Fundamental
Linguagem: Python 3  |  Biblioteca: pygame
=====================================================================

COMO EXECUTAR:
    pip install pygame
    python main.py   (ou dois cliques no arquivo .pyw, no Windows)

Toda a lógica matemática do programa original (subprogramas de cálculo,
matriz de questões, ternas, tabela de ângulos notáveis, histórico) foi
mantida. O que mudou foi a camada de entrada/saída: no lugar de
input()/print() agora existem telas, botões, campos de texto e desenhos
do triângulo.

MAPA DAS ESTRUTURAS OBRIGATÓRIAS:
  [1] CONDICIONAIS (if/elif/else) ....... validações, eventos, quiz, mensagens
  [2] REPETIÇÃO (while/for) ............. laço principal, tabelas, ternas, quiz
  [3] STRINGS ........................... formatação de números, rótulos, campos
  [4] LISTAS / MATRIZES ................. banco de questões, ternas, tabela de
                                          ângulos notáveis, histórico
  [5] SUBPROGRAMAS (funções/classes) .... todas as funções e classes abaixo

TECLAS ÚTEIS: TAB (próximo campo) | ENTER (confirmar) | ESC (voltar ao menu)
=====================================================================
"""

import logging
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

LOG = configuracao.LOG


from util_desenho import *
from util_desenho import _PALETA, _cache_sombras, _converter, _estado_cursor
from componentes import Botao, CampoTexto, alternar_foco
from telas import (
    DICAS, TELAS, Tela, TelaCalculadora, TelaConfig, TelaHistorico,
    TelaMenu, TelaNome, TelaPerfil, TelaPitagoras, TelaQuiz,
    TelaTabela, TelaTeoria, TelaTernas, TelaTrigonometria,
)

def _eventos(*nomes: str):
    """[5] Conjunto de tipos de evento que existem nesta versão do pygame."""
    return {getattr(pygame, n) for n in nomes if hasattr(pygame, n)}


EV_FOCO_PERDIDO = _eventos("WINDOWFOCUSLOST", "APP_WILLENTERBACKGROUND")
EV_FOCO_GANHO = _eventos("WINDOWFOCUSGAINED", "APP_DIDENTERFOREGROUND")
EV_TOQUE = _eventos("FINGERDOWN")

IDLE_FPS = 20                # quando nada muda na tela, o laço só verifica eventos
FPS_SEGUNDO_PLANO = 5        # janela sem foco / app em segundo plano

LEGENDA_CABECALHO = {"menu": "MENU PRINCIPAL"}
TITULOS_ESPECIAIS = {"menu": "Pythagora"}


class App:
    """[5] Controla a janela, a tela atual, as configurações e os dados salvos."""

    def __init__(self, caminho_dados: str | None = None):
        pygame.init()
        pygame.display.set_caption("Pythagora")
        self.movel = configuracao.eh_android()
        self.caminho_dados = caminho_dados or configuracao.caminho_padrao()
        self.dados = configuracao.carregar(self.caminho_dados, self.movel)
        self.historico = self.dados.historico            # mesma lista: o que entra aqui é salvo
        try:                                             # janela redimensionável e escalável
            self.janela = pygame.display.set_mode((LARGURA_JANELA, ALTURA_JANELA),
                                                  pygame.SCALED | pygame.RESIZABLE)
        except (pygame.error, AttributeError):
            self.janela = pygame.display.set_mode((LARGURA_JANELA, ALTURA_JANELA))
        self.relogio = pygame.time.Clock()
        self.rodando = True
        self.em_foco = True
        self.sujo = True                                 # precisa redesenhar?
        self.viu_toque = False
        self.texto_ativo = False
        self.tela_cheia_atual = False
        self.fade = 0
        self.cursor_mao = False
        self.veu = None
        self.anterior = None             # quadro da tela anterior (transição suave)
        self.rect_chip = None            # etiqueta do jogador no cabeçalho (abre o perfil)
        self.xp_exibido = float(self.dados.xp)   # XP mostrado nas barras (anima até o valor real)
        self.nivel_anim = None           # banner de "subiu de nível"
        self.salvar_em = None            # salvamento adiado (evita gravar a cada resposta)
        self.faixa_cabecalho = None
        self.sombra_cabecalho = None
        self.btn_menu = Botao((0, 10, 130, 44), "← Menu", "laranja", tam=20)
        self.btn_config = Botao((0, 10, 110, 44), "Config", "chip", "branco_fixo", tam=20)
        self.btn_tema = Botao((0, 10, 124, 44), "Claro", "chip", "branco_fixo", tam=18, icone="sol")
        self.botoes_cab = []
        self.borda_chip = LARGURA_JANELA - 20
        self.fundo = None
        self.aplicar_config()
        self.ir("menu" if self.dados.nome else "nome")

    # ----- dados e configurações ------------------------------------
    @property
    def nome(self):
        return self.dados.nome or "Estudante"

    @nome.setter
    def nome(self, valor: str):
        self.dados.nome = valor

    @property
    def modo_toque(self):
        """[1] Teclado na tela: sempre/nunca, ou automático (celular ou toque detectado)."""
        opcao = self.dados.config.teclado
        if opcao == "sempre":
            return True
        if opcao == "nunca":
            return False
        return self.movel or self.viu_toque

    def agendar_salvamento(self, atraso=1.5):
        """[5] Pede para gravar em breve; várias mudanças seguidas viram UMA gravação."""
        if self.salvar_em is None:
            self.salvar_em = agora() + atraso

    def salvar_se_pendente(self):
        """[5] Grava o progresso adiado quando o prazo vence (no máximo 1 gravação por ~1,5 s)."""
        if self.salvar_em is not None and agora() >= self.salvar_em:
            self.salvar()

    def salvar(self):
        self.salvar_em = None
        try:
            configuracao.salvar(self.dados, self.caminho_dados)
        except OSError as erro:
            LOG.warning("Não foi possível salvar os dados em %s: %s", self.caminho_dados, erro)

    def aplicar_config(self):
        cfg = self.dados.config
        PERFIL.update(configuracao.PERFIS[cfg.qualidade])
        if TEMA_ATIVO != cfg.tema or not getattr(self, "tema_pronto", False):
            aplicar_tema(cfg.tema)                       # troca imediata, sem reiniciar
            _cache_sombras.clear()                       # sombra depende da cor do tema
            self.faixa_cabecalho = gradiente_vertical(LARGURA_JANELA, TOPO, _PALETA["cab_topo"], _PALETA["cab_base"])
            self.sombra_cabecalho = self.criar_sombra_cabecalho()
            self.veu = None
            self.anterior = None
            self.tema_pronto = True
        self.fundo = self.criar_fundo()
        if cfg.tela_cheia != self.tela_cheia_atual:
            pygame.display.toggle_fullscreen()
            self.tela_cheia_atual = cfg.tela_cheia
        self.sujo = True

    def mudar_config(self, chave: str, valor):
        setattr(self.dados.config, chave, valor)
        self.aplicar_config()
        self.salvar()

    def alternar_tema(self):
        """[5] Claro <-> escuro na hora (sem reiniciar); a escolha é salva em dados.json."""
        self.mudar_config("tema", tema.alternar(TEMA_ATIVO))

    def apagar_historico(self):
        self.dados.historico.clear()
        self.salvar()

    def criar_sombra_cabecalho(self):
        """[5] Faixa translúcida sob o cabeçalho (cor da sombra depende do tema)."""
        sup = pygame.Surface((LARGURA_JANELA, 8), pygame.SRCALPHA)
        for i in range(8):                               # [2]
            pygame.draw.line(sup, (*_PALETA["sombra"], int(45 * (1 - i / 8) ** 2)), (0, i), (LARGURA_JANELA, i))
        return sup.convert_alpha()

    def criar_fundo(self):
        """[5] [1] Fundo pré-renderizado UMA vez; o perfil de qualidade escolhe o estilo."""
        modo = PERFIL["fundo"]
        if modo == "solido":
            fundo = pygame.Surface((LARGURA_JANELA, ALTURA_JANELA))
            fundo.fill(_PALETA["bg"])
            return _converter(fundo)
        fundo = gradiente_vertical(LARGURA_JANELA, ALTURA_JANELA, _PALETA["fundo_topo"], _PALETA["fundo_base"])
        if modo == "decorado":
            base = ALTURA_JANELA - RODAPE
            for pontos in ([(LARGURA_JANELA, base), (LARGURA_JANELA - 460, base),
                            (LARGURA_JANELA, base - 330)],
                           [(0, base), (300, base), (0, base - 220)]):
                pygame.draw.polygon(fundo, _PALETA["fundo_deco"], pontos)
                pygame.draw.polygon(fundo, _PALETA["fundo_deco_borda"], pontos, 3)
        return fundo

    # ----- navegação -------------------------------------------------
    def ir(self, chave: str):
        if chave == "sair":                              # [1]
            self.encerrar()
            return
        if PERFIL["fade"] and getattr(self, "tela_atual", None) is not None:
            self.anterior = self.janela.copy()           # guarda o quadro atual p/ a transição
        self.chave = chave
        self.tela_atual = TELAS[chave](self)
        self.fade = 255 if PERFIL["fade"] else 0
        self.sujo = True
        self.montar_cabecalho()

    def encerrar(self):
        self.salvar()
        self.rodando = False

    def montar_cabecalho(self):
        """[5] Posiciona, da direita para a esquerda, os botões do cabeçalho desta tela."""
        self.botoes_cab = []
        if self.chave not in ("nome", "menu"):
            self.botoes_cab.append(self.btn_menu)
        if self.chave not in ("nome", "configuracao"):
            self.botoes_cab.append(self.btn_config)
        self.botoes_cab.append(self.btn_tema)            # tema: acessível em todas as telas
        x = LARGURA_JANELA - 20
        for b in self.botoes_cab:                        # [2]
            b.rect.x = x - b.rect.w
            x = b.rect.x - 12
        self.borda_chip = x

    # ----- entrada ---------------------------------------------------
    def clicou_cabecalho(self, ev: pygame.Event):
        for b in self.botoes_cab:
            if b.clicou(ev):
                if b is self.btn_menu:
                    self.ir("menu")
                elif b is self.btn_config:
                    self.ir("configuracao")
                else:
                    self.alternar_tema()
                return True
        r = self.rect_chip                               # clicar no jogador abre o perfil
        if (r is not None and self.chave not in ("nome", "perfil")
                and ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and r.collidepoint(ev.pos)):
            self.ir("perfil")
            return True
        return False

    def tratar_evento(self, ev: pygame.Event):
        """[5] [1] Camada de entrada única: teclado, mouse, toque, foco e ciclo de vida."""
        self.sujo = True
        tipo = ev.type
        if tipo == pygame.QUIT:
            self.encerrar()
        elif tipo in EV_FOCO_PERDIDO:                    # perdeu o foco / foi para 2º plano
            self.em_foco = False
            self.salvar()
        elif tipo in EV_FOCO_GANHO:
            self.em_foco = True
        elif tipo in EV_TOQUE:                           # o mouse "emulado" cuida do clique
            self.viu_toque = True
        elif tipo == pygame.KEYDOWN and ev.key == pygame.K_F11:
            self.mudar_config("tela_cheia", not self.dados.config.tela_cheia)
        elif (tipo == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE
              and self.chave not in ("nome", "menu")):
            self.ir("menu")
        elif self.clicou_cabecalho(ev):
            pass
        else:
            self.tela_atual.evento(ev)

    def sincronizar_texto(self):
        """[5] Liga/desliga o teclado do sistema (celular) só para campos de texto livre."""
        campo = self.tela_atual.campo_ativo()
        quer = self.modo_toque and campo is not None and not campo.so_numero
        if quer != self.texto_ativo and hasattr(pygame.key, "start_text_input"):
            self.texto_ativo = quer
            if quer:
                pygame.key.start_text_input()
            else:
                pygame.key.stop_text_input()
        _estado_cursor["usar_textinput"] = self.texto_ativo

    # ----- desenho ---------------------------------------------------
    def desenhar_cabecalho(self):
        j = self.janela
        if self.faixa_cabecalho is not None:
            j.blit(self.faixa_cabecalho, (0, 0))
        if self.sombra_cabecalho is not None:
            j.blit(self.sombra_cabecalho, (0, TOPO))
        desenhar_logo(j, 38, 14, 0.5, fixo=True, formula=False)           # símbolo do Pythagora
        # etiqueta do jogador: calculada ANTES do título para saber quanto espaço sobra para ele
        self.rect_chip = None
        limite = self.borda_chip
        if self.chave != "nome":
            nome = self.nome
            while fonte(18, True).size(nome)[0] > 150 and len(nome) > 1:  # [2] nome longo é abreviado
                nome = nome[:-2] + "…"
            nivel = f"Nv {progresso.nivel_do_xp(self.dados.xp)}"
            larg_nivel = fonte(14, True).size(nivel)[0] + 16
            larg = fonte(18, True).size(nome)[0] + larg_nivel + 62
            r = pygame.Rect(self.borda_chip - larg, 14, larg, 36)
            self.rect_chip = r
            limite = r.x
            sobre = r.collidepoint(pygame.mouse.get_pos())
            if sobre:
                _estado_cursor["mao"] = True
            caixa(j, r, _PALETA["chip_hover"] if sobre else _PALETA["chip"], 18, com_sombra=False)
            pygame.draw.circle(j, _PALETA["laranja"], (r.x + 20, r.centery), 13)
            escrever(j, nome[:1].upper(), 15, _PALETA["sobre_cor"], (r.x + 20, r.centery), True, "centro")
            escrever(j, nome, 18, _PALETA["branco_fixo"], (r.x + 42, r.centery), True)
            pygame.draw.rect(j, _PALETA["xp"], (r.right - larg_nivel - 6, r.y + 7, larg_nivel, 22), border_radius=11)
            escrever(j, nivel, 14, _PALETA["texto_sobre_xp"], (r.right - 6 - larg_nivel / 2, r.centery), True, "centro")
        escrever(j, LEGENDA_CABECALHO.get(self.chave, "PYTHAGORA"), 12, _PALETA["cab_legenda"], (70, 19), True)
        titulo = TITULOS_ESPECIAIS.get(self.chave, self.tela_atual.titulo)
        if titulo is not None:
            escrever_ajustado(j, titulo, 26, _PALETA["branco_fixo"], (70, 42), limite - 16 - 70, True)   # nunca invade a etiqueta
        self.btn_tema.texto = tema.ROTULOS[TEMA_ATIVO]                    # indicador do tema ativo
        self.btn_tema.icone = "sol" if TEMA_ATIVO == "claro" else "lua"
        for b in self.botoes_cab:
            b.desenhar(j)

    def desenhar_rodape(self):
        j = self.janela
        y = ALTURA_JANELA - RODAPE
        pygame.draw.rect(j, _PALETA["rodape_fundo"], (0, y, LARGURA_JANELA, RODAPE))
        pygame.draw.line(j, _PALETA["rodape_linha"], (0, y), (LARGURA_JANELA, y), 1)
        escrever(j, DICAS.get(self.chave, ""), 16, _PALETA["cinza"], (20, y + RODAPE / 2))
        escrever(j, "F11: tela cheia", 16, _PALETA["cinza"], (LARGURA_JANELA - 20, y + RODAPE / 2), False, "dir")

    def mostrar_nivel(self, nivel: int):
        """[5] Dispara o banner "subiu de nível" (com poucas partículas, se a qualidade permitir)."""
        particulas = []
        if PERFIL["fade"]:                               # [1] qualidade baixa: só o banner
            cores = ["xp", "laranja", "azul", "verde", "roxo"]   # nomes: acompanham a troca de tema
            for _ in range(22):                          # [2] limite fixo de partículas
                ang = random.uniform(0, 2 * math.pi)
                vel = random.uniform(120, 320)
                particulas.append([500.0, TOPO + 58.0, math.cos(ang) * vel, math.sin(ang) * vel,
                                   random.choice(cores), random.uniform(3, 6)])
        self.nivel_anim = {"nivel": nivel, "t0": agora(), "particulas": particulas}
        self.sujo = True

    def desenhar_nivel(self):
        a = self.nivel_anim
        if a is None:
            return
        DURACAO = 3.2
        t = agora() - a["t0"]
        if t >= DURACAO:                                 # terminou: libera tudo
            self.nivel_anim = None
            return
        _estado_cursor["animando"] = True
        j = self.janela
        dt = _estado_cursor["dt"]
        if t < 1.8:                                      # partículas (gravidade simples)
            for q in a["particulas"]:
                q[0] += q[2] * dt
                q[1] += q[3] * dt
                q[3] += 420 * dt
                raio = max(1, int(q[5] * (1 - t / 1.8)))
                pygame.draw.circle(j, C(q[4]), (int(q[0]), int(q[1])), raio)
        entra = suave_saida(t / 0.45)
        sai = suave_saida((t - (DURACAO - 0.45)) / 0.45)
        y = TOPO + 14 - (1 - entra) * 120 - sai * 120
        r = pygame.Rect(290, int(y), 420, 88)
        sombra(j, r, 20, 12, 50)
        caixa(j, r, _PALETA["banner"], 20, _PALETA["xp"], 3, com_sombra=False)
        pygame.draw.circle(j, _PALETA["xp"], (r.x + 52, r.centery), 32)
        escrever(j, str(a["nivel"]), 34, _PALETA["texto_sobre_xp"], (r.x + 52, r.centery), True, "centro")
        escrever(j, "SUBIU DE NÍVEL!", 20, _PALETA["xp"], (r.x + 100, r.y + 30), True)
        escrever_ajustado(j, progresso.titulo_do_nivel(a["nivel"]), 24, _PALETA["branco_fixo"], (r.x + 100, r.y + 60), 300, True)

    def desenhar_quadro(self):
        _estado_cursor["mao"] = False                    # os componentes preenchem durante o desenho
        _estado_cursor["animando"] = False
        _estado_cursor["periodico"] = 0
        self.xp_exibido = animar(self.xp_exibido, float(self.dados.xp), 5.0)   # barra de XP suave
        if self.fundo is not None:
            self.janela.blit(self.fundo, (0, 0))
        self.tela_atual.desenhar(self.janela)
        if self.fade > 0:                                # [1] transição: a tela anterior some aos poucos
            if self.anterior is not None:
                self.anterior.set_alpha(int(self.fade))
                self.janela.blit(self.anterior, (0, TOPO),
                                 pygame.Rect(0, TOPO, LARGURA_JANELA, ALTURA_JANELA - TOPO - RODAPE))
            else:                                        # primeira tela: véu claro
                if self.veu is None:                     # criado uma única vez
                    self.veu = _converter(pygame.Surface((LARGURA_JANELA, ALTURA_JANELA - TOPO - RODAPE)))
                    self.veu.fill(_PALETA["bg"])
                self.veu.set_alpha(int(self.fade))
                self.janela.blit(self.veu, (0, TOPO))
            self.fade = max(0, self.fade - 255 * _estado_cursor["dt"] / 0.2)
        else:
            self.anterior = None                         # libera a memória do quadro antigo
        self.desenhar_cabecalho()
        self.desenhar_rodape()
        self.desenhar_nivel()                            # por cima de tudo
        if _estado_cursor["mao"] != self.cursor_mao:     # só troca quando muda
            self.cursor_mao = _estado_cursor["mao"]
            atualizar_cursor(self.cursor_mao)
        self.sincronizar_texto()
        pygame.display.flip()

    def executar(self):
        """[2] Laço principal: só redesenha quando algo mudou (economiza CPU e bateria)."""
        ultimo = 0
        while self.rodando:
            for ev in pygame.event.get():
                self.tratar_evento(ev)
            t_ms = pygame.time.get_ticks()
            self.salvar_se_pendente()
            periodico = _estado_cursor["periodico"]
            precisa = (self.sujo or _estado_cursor["animando"] or self.fade > 0
                       or (periodico and t_ms - ultimo >= periodico))
            if self.rodando and self.em_foco and precisa:
                self.sujo = False
                self.desenhar_quadro()
                ultimo = t_ms
                fps = self.dados.config.fps
            else:
                fps = IDLE_FPS if self.em_foco else FPS_SEGUNDO_PLANO
            ms = self.relogio.tick(fps)
            _estado_cursor["dt"] = min(0.05, ms / 1000.0)
        pygame.quit()


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    App().executar()


# Só executa o programa se o arquivo for rodado diretamente
if __name__ == "__main__":
    main()
