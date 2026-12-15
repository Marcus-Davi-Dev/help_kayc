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

# =====================================================================
# CONSTANTES VISUAIS
# =====================================================================
LARGURA_JANELA, ALTURA_JANELA = 1000, 730
TOPO = 64            # altura da barra de título
RODAPE = 30          # altura da barra de dicas (fica abaixo dos 700 px de conteúdo)
FPS = 60

# --- Cores: vêm do tema ativo (tema.py). Os nomes em MAIÚSCULAS abaixo são publicados por
# aplicar_tema() e mudam quando o tema muda. Quem GUARDA uma cor por muito tempo (botões, mensagens)
# deve guardar o NOME ("verde") e resolver com C() na hora de desenhar. ---
_PALETA: dict[str, tuple[int, int, int]] = {}
TEMA_ATIVO = tema.TEMA_PADRAO


def C(cor: str | tuple[int, int, int]):
    """[5] Resolve um nome de cor ("azul", "painel"...) para RGB no tema atual; RGB passa direto."""
    return _PALETA[cor] if isinstance(cor, str) else cor


def aplicar_tema(nome: str):
    """[5] Troca o tema na hora: republica todas as cores como constantes do módulo."""
    global TEMA_ATIVO
    TEMA_ATIVO = nome if nome in tema.TEMAS else tema.TEMA_PADRAO
    _PALETA.clear()
    _PALETA.update(tema.paleta(TEMA_ATIVO))
    for chave, valor in _PALETA.items():
        globals()[chave.upper()] = valor


aplicar_tema(tema.TEMA_PADRAO)

NOMES_FONTES = "dejavusans,segoeui,arial,liberationsans,freesans,helvetica"
_cache_fontes: dict[tuple[int, bool], pygame.Font] = {}


# =====================================================================
# SUBPROGRAMAS DE APOIO GRÁFICO  [5]
# =====================================================================
def fonte(tamanho: int, negrito=False):
    """[5] Devolve uma fonte (com cache para não recriar a cada quadro)."""
    chave = (tamanho, negrito)
    if chave not in _cache_fontes:
        _cache_fontes[chave] = pygame.font.SysFont(NOMES_FONTES, tamanho, bold=negrito)
    return _cache_fontes[chave]


def escrever(tela: pygame.Surface, conteudo: str, tam: int, cor: str | tuple[int, int, int], pos: tuple[float, float], negrito=False, ancora="esq"):
    """[5] [3] Desenha um texto. 'ancora' define o que 'pos' representa:
    esq = meio-esquerda | centro | dir = meio-direita | topo = canto sup. esq."""
    superficie = renderizar(conteudo, tam, negrito, C(cor))
    larg, alt = superficie.get_size()
    px, py = pos
    if ancora == "centro":                       # [1]
        destino = (px - larg / 2, py - alt / 2)
    elif ancora == "dir":
        destino = (px - larg, py - alt / 2)
    elif ancora == "topo":
        destino = (px, py)
    else:
        destino = (px, py - alt / 2)
    tela.blit(superficie, destino)
    return pygame.Rect(destino[0], destino[1], larg, alt)


def _quebrar_texto(conteudo: str, f: pygame.Font, largura: float):
    """[5] [3] [2] Quebra um texto em linhas que caibam em 'largura' pixels."""
    linhas = []
    for paragrafo in conteudo.split("\n"):       # [2]
        atual = ""
        for palavra in paragrafo.split(" "):
            teste = (atual + " " + palavra).strip()
            if f.size(teste)[0] <= largura:      # [1]
                atual = teste
            else:
                if atual:
                    linhas.append(atual)
                atual = palavra
        linhas.append(atual)
    return linhas


def lerp_cor(c1: str | tuple[int, int, int] | tuple[int, ...], c2: str | tuple[int, int, int] | tuple[int, ...], t: float) -> tuple[int, int, int]:
    """[5] Mistura duas cores RGB (t=0 -> c1, t=1 -> c2)."""
    t = max(0.0, min(1.0, t))
    if (len(c1) != 3 and not isinstance(c1, str)) or (len(c2) != 3 and not isinstance(c2, str)):
        raise ValueError
    c1, c2 = C(c1), C(c2)
    return (int(c1[0] + (c2[0] - c1[0]) * t), int(c1[1] + (c2[1] - c1[1]) * t), int(c1[2] + (c2[2] - c1[2]) * t))


_cache_sombras = {}


def sombra(tela: pygame.Surface, rect: pygame.Rect, raio=14, alcance=10, intensidade=34):
    """[5] Sombra suave sob um cartão (superfície translúcida guardada em cache)."""
    if not PERFIL["sombras"]:                   # perfil de baixa qualidade
        return
    rect = pygame.Rect(rect)
    chave = (rect.width, rect.height, raio, alcance, intensidade)
    if chave not in _cache_sombras:
        sup = pygame.Surface((rect.width + 2 * alcance, rect.height + 2 * alcance),
                             pygame.SRCALPHA)
        for i in range(alcance):                 # [2] camadas de fora para dentro
            alfa = int(intensidade * ((i + 1) / alcance) ** 2)
            r = pygame.Rect(i, i, rect.width + 2 * (alcance - i), rect.height + 2 * (alcance - i))
            pygame.draw.rect(sup, (*_PALETA["sombra"], alfa), r, border_radius=raio + alcance - i)
        _cache_sombras[chave] = sup.convert_alpha()
    tela.blit(_cache_sombras[chave], (rect.x - alcance, rect.y - alcance + 4))


def caixa(tela: pygame.Surface, rect: pygame.Rect, cor: str | tuple[int, int, int] | tuple[int, ...], raio=14, borda=None, largura_borda=2, com_sombra=None):
    """[5] Retângulo arredondado. Cartões brancos grandes ganham sombra automática."""
    rect = pygame.Rect(rect)
    if len(cor) != 3 and not isinstance(cor, str):
        raise ValueError
    cor = C(cor)
    borda = C(borda) if borda else None
    if com_sombra is None:                       # [1]
        com_sombra = cor == _PALETA["painel"] and rect.height >= 50
    if com_sombra:
        sombra(tela, rect, raio)
    pygame.draw.rect(tela, cor, rect, border_radius=raio)
    if borda:
        pygame.draw.rect(tela, borda, rect, width=largura_borda, border_radius=raio)


def escurecer(cor: str | tuple[int, int, int], fator: float):
    """[5] Escurece (fator<1) ou clareia (fator>1) uma cor RGB."""
    cor = C(cor)
    return tuple(max(0, min(255, int(c * fator))) for c in cor)


# Estado compartilhado entre componentes e o laço principal:
#   mao      -> o mouse está sobre algo clicável (cursor vira mãozinha)
#   animando -> alguma animação ainda não terminou (precisa de mais quadros)
#   periodico-> intervalo (ms) em que a tela precisa ser redesenhada mesmo parada (cursor piscando)
#   dt       -> segundos desde o último quadro (animações independentes do FPS)
_estado_cursor: dict[str, bool | float] = {"mao": False, "animando": False, "periodico": 0, "dt": 1 / 60,
                  "usar_textinput": False}
PERFIL = dict(configuracao.PERFIS["alta"])     # ajustado por App.aplicar_config()


# --- Padrões visuais compartilhados (espaçamento, raio dos cartões, altura dos botões) ---
RAIO_CARTAO = 18
ALT_BOTAO = 48                   # altura padrão dos botões de ação (área de clique confortável)
ALT_CAMPO = 48                   # altura padrão dos campos de texto (alinha com os botões ao lado)
ESPACO_BOTOES = 16               # distância padrão entre botões de um mesmo grupo
T_TITULO = 32                    # tamanho de fonte: título de tela


def grupo_centralizado(larguras: tuple[int, ...] | list[int], y: int, altura=ALT_BOTAO, x0=0, area=LARGURA_JANELA, espaco=ESPACO_BOTOES):
    """[5] Retângulos lado a lado, com espaçamento uniforme, centralizados na faixa [x0, x0+area]."""
    total = sum(larguras) + espaco * (len(larguras) - 1)
    x = x0 + (area - total) / 2
    rects: list[pygame.Rect] = []
    for larg in larguras:                        # [2]
        rects.append(pygame.Rect(int(round(x)), int(y), int(larg), int(altura)))
        x += larg + espaco
    return rects


def agora():
    """[5] Tempo em segundos (usado para medir a duração das animações)."""
    return pygame.time.get_ticks() / 1000.0


def suave_saida(t: float):
    """[5] Easing: começa rápido e desacelera (0..1 -> 0..1)."""
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def andamento(t0: float, duracao: float, atraso=0.0):
    """[5] Progresso suavizado (0..1) de uma animação iniciada em t0.
    Enquanto não termina, avisa o laço principal para continuar redesenhando."""
    p = (agora() - t0 - atraso) / duracao
    if p < 1:
        _estado_cursor["animando"] = True
    return suave_saida(p)


def animar(valor: float, alvo: float, velocidade=18.0):
    """[5] Aproxima 'valor' de 'alvo' com suavização exponencial baseada no tempo real (dt).
    No perfil de baixa qualidade, salta direto para o alvo (sem animação)."""
    if not PERFIL["hover_anim"]:
        return alvo
    novo = valor + (alvo - valor) * (1.0 - math.exp(-velocidade * _estado_cursor["dt"]))
    if abs(novo - alvo) < 0.01:
        return alvo
    _estado_cursor["animando"] = True
    return novo


_cache_textos = {}


def renderizar(conteudo: str, tam: int, negrito: bool, cor: tuple[int, int, int]):
    """[5] [3] Renderiza um texto uma única vez e reaproveita nos quadros seguintes."""
    chave = (conteudo, tam, negrito, cor)
    sup = _cache_textos.get(chave)
    if sup is None:
        if len(_cache_textos) > 800:             # limite de memória
            _cache_textos.clear()
        sup = fonte(tam, negrito).render(conteudo, True, cor)
        _cache_textos[chave] = sup
    return sup


_cache_quebras = {}


def quebrar_texto(conteudo: str, f: pygame.Font, largura: int):
    """[5] [3] Versão com cache de _quebrar_texto (o resultado só depende dos 3 argumentos)."""
    chave = (conteudo, largura, id(f))
    if chave not in _cache_quebras:
        if len(_cache_quebras) > 400:
            _cache_quebras.clear()
        _cache_quebras[chave] = _quebrar_texto(conteudo, f, int(largura))
    return _cache_quebras[chave]


def _converter(sup: pygame.Surface):
    """[5] Converte para o formato de pixels da tela (blits muito mais rápidos)."""
    return sup.convert() if pygame.display.get_surface() is not None else sup



def atualizar_cursor(mao: bool):
    """[5] Troca o cursor do mouse (seta <-> mãozinha) quando está sobre algo clicável."""
    try:
        pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if mao else pygame.SYSTEM_CURSOR_ARROW)
    except Exception:                            # pygame antigo: ignora
        pass


def gradiente_vertical(larg: int, alt: int, cor_topo: tuple[int, int, int], cor_base):
    """[5] [2] Cria uma superfície com degradê vertical."""
    sup = pygame.Surface((larg, alt))
    for y in range(alt):
        pygame.draw.line(sup, lerp_cor(cor_topo, cor_base, y / max(1, alt - 1)), (0, y), (larg, y))
    return _converter(sup)


def escrever_ajustado(tela: pygame.Surface, conteudo: str, tam: int, cor: str | tuple[int, int, int], pos, larg_max, negrito=False, ancora="esq"):
    """[5] [3] Escreve um texto reduzindo a fonte até caber em 'larg_max' pixels."""
    while fonte(tam, negrito).size(conteudo)[0] > larg_max and tam > 11:
        tam -= 1
    return escrever(tela, conteudo, tam, cor, pos, negrito, ancora)


def chip(tela: pygame.Surface, conteudo: str, tam: int, cor: str | tuple[int, int, int], pos: tuple[int, int], ancora="centro"):
    """[5] Etiqueta (texto dentro de uma caixinha branca com borda colorida)."""
    if not conteudo:
        return
    f = fonte(tam, True)
    w, h = f.size(conteudo)
    larg, alt = w + 16, h + 6
    px, py = pos
    if ancora == "dir":
        x = px - larg
    elif ancora == "esq":
        x = px
    else:
        x = px - larg / 2
    r = pygame.Rect(int(x), int(py - alt / 2), int(larg), int(alt))
    caixa(tela, r, _PALETA["painel"], 9, cor, 2, com_sombra=False)
    tela.blit(renderizar(conteudo, tam, True, C(cor)), (r.x + 8, r.y + 3))


def fracao_xp(xp: float):
    """[5] Progresso no nível atual para um XP possivelmente fracionário (barra animada)."""
    p = progresso.progresso(int(xp))
    if not p.xp_necessario:                      # [1] nível máximo
        return p, 1.0
    dentro = xp - progresso.xp_para_nivel(p.nivel)
    return p, max(0.0, min(1.0, dentro / p.xp_necessario))


def desenhar_barra_xp(tela: pygame.Surface, rect: pygame.Rect, xp: float, com_texto=True):
    """[5] Barra de XP reutilizável (menu, perfil, quiz). 'xp' pode ser animado (float).
    O texto é desenhado em duas cores recortadas: escuro sobre o âmbar e cor de texto sobre o trilho."""
    p, frac = fracao_xp(xp)
    caixa(tela, rect, _PALETA["trilho"], rect.h // 2, _PALETA["borda_suave"], 1, com_sombra=False)
    larg = max(rect.h, int(rect.w * frac)) if frac > 0 else 0
    if larg:
        caixa(tela, pygame.Rect(rect.x, rect.y, larg, rect.h), _PALETA["xp"], rect.h // 2, com_sombra=False)
        pygame.draw.line(tela, _PALETA["xp_brilho"], (rect.x + rect.h // 2, rect.y + 3),
                         (rect.x + larg - rect.h // 2, rect.y + 3), 2)         # brilho
    if com_texto and rect.h >= 16:
        if p.xp_necessario:
            texto = f"{int(xp) - progresso.xp_para_nivel(p.nivel)} / {p.xp_necessario} XP"
        else:
            texto = "Nível máximo"
        tam = max(11, rect.h - 8)
        sobre_xp = renderizar(texto, tam, True, _PALETA["texto_sobre_xp"])
        sobre_trilho = renderizar(texto, tam, True, _PALETA["texto"])
        w, h = sobre_xp.get_size()
        pos = (rect.centerx - w / 2, rect.centery - h / 2)
        anterior = tela.get_clip()
        if larg:
            tela.set_clip(pygame.Rect(rect.x, rect.y, larg, rect.h))
            tela.blit(sobre_xp, pos)
        tela.set_clip(pygame.Rect(rect.x + larg, rect.y, rect.w - larg, rect.h))
        tela.blit(sobre_trilho, pos)
        tela.set_clip(anterior)
    return p


def icone_status(tela: pygame.Surface, tipo: str, centro: tuple[float, float], cor: str | tuple[int, int, int], r=19):
    """[5] [1] Círculo colorido com ✓ (ok), ✕ (erro) ou ! (alerta) desenhados."""
    cx, cy = int(centro[0]), int(centro[1])
    cor = C(cor)
    pygame.draw.circle(tela, cor, (cx, cy), r)
    if tipo == "ok":
        pygame.draw.lines(tela, _PALETA["sobre_cor"], False, [(cx - 9, cy), (cx - 3, cy + 7), (cx + 9, cy - 7)], 4)
    elif tipo == "erro":
        pygame.draw.line(tela, _PALETA["sobre_cor"], (cx - 7, cy - 7), (cx + 7, cy + 7), 4)
        pygame.draw.line(tela, _PALETA["sobre_cor"], (cx - 7, cy + 7), (cx + 7, cy - 7), 4)
    else:
        escrever(tela, "!", 28, _PALETA["sobre_cor"], (cx, cy), True, "centro")


def desenhar_icone(tela: pygame.Surface, nome: str, centro: tuple[float, float], cor: str | tuple[int, int, int], s=20, fundo: str | tuple[int, int, int] | None = None):
    """[5] [1] Ícones simples (feitos só com formas) para os cartões do menu e botões.
    'fundo' é a cor atrás do ícone (usada só para recortar a lua)."""
    cx, cy = centro
    cor = C(cor)

    def R(x: float, y: float, w: float, h: float):
        return pygame.Rect(int(x), int(y), int(w), int(h))

    base = cy + s * 0.8
    if nome == "teoria":                         # livro aberto
        pygame.draw.rect(tela, cor, R(cx - s, cy - s * 0.75, s - 2, s * 1.5), 3, border_radius=3)
        pygame.draw.rect(tela, cor, R(cx + 2, cy - s * 0.75, s - 2, s * 1.5), 3, border_radius=3)
    elif nome == "pitagoras":                    # triângulo retângulo
        pygame.draw.polygon(tela, cor, [(cx - s, base), (cx + s, base), (cx - s, cy - s * 0.8)], 3)
        pygame.draw.lines(tela, cor, False,
                          [(cx - s + 9, base), (cx - s + 9, base - 9), (cx - s, base - 9)], 2)
    elif nome == "trigonometria":                # triângulo com ângulo
        pygame.draw.polygon(tela, cor, [(cx - s, base), (cx + s, base), (cx - s, cy - s * 0.8)], 3)
        pygame.draw.arc(tela, cor, R(cx + s - 16, base - 16, 32, 32), math.pi - 0.75, math.pi, 3)
    elif nome == "tabela":                       # transferidor
        pygame.draw.arc(tela, cor, R(cx - s, cy - s * 0.4, 2 * s, 2 * s), 0, math.pi, 3)
        pygame.draw.line(tela, cor, (cx - s, cy + s * 0.6), (cx + s, cy + s * 0.6), 3)
        pygame.draw.line(tela, cor, (cx, cy + s * 0.6), (cx + s * 0.7, cy - s * 0.1), 2)
    elif nome == "ternas":
        escrever(tela, "3·4·5", 20, cor, (cx, cy), True, "centro")
    elif nome == "quiz":
        escrever(tela, "?", 44, cor, (cx, cy), True, "centro")
    elif nome == "historico":                    # gráfico de barras
        for k, alt in enumerate((14, 26, 38)):
            pygame.draw.rect(tela, cor, R(cx - s + k * 15, base - alt, 11, alt), border_radius=2)
    elif nome == "sol":                          # tema claro
        pygame.draw.circle(tela, cor, (int(cx), int(cy)), max(3, int(s * 0.42)))
        for k in range(8):                       # [2] raios
            ang = k * math.pi / 4
            pygame.draw.line(tela, cor, (cx + math.cos(ang) * s * 0.68, cy + math.sin(ang) * s * 0.68),
                             (cx + math.cos(ang) * s * 0.95, cy + math.sin(ang) * s * 0.95), 2)
    elif nome == "lua":                          # tema escuro (crescente)
        pygame.draw.circle(tela, cor, (int(cx), int(cy)), max(4, int(s * 0.72)))
        pygame.draw.circle(tela, C(fundo) if fundo is not None else _PALETA["painel"],
                           (int(cx + s * 0.38), int(cy - s * 0.30)), max(3, int(s * 0.62)))
    else:                                        # sair: porta + seta
        pygame.draw.rect(tela, cor, R(cx - s, cy - s * 0.8, s, s * 1.6), 3, border_radius=3)
        pygame.draw.line(tela, cor, (cx - 2, cy), (cx + s, cy), 3)
        pygame.draw.lines(tela, cor, False,
                          [(cx + s - 8, cy - 8), (cx + s, cy), (cx + s - 8, cy + 8)], 3)


# =====================================================================
# CORES POR NÍVEL (cálculos, questões e classificação ficam em logica.py)
# =====================================================================
COR_NIVEL = {"Fácil": "verde", "Médio": "laranja", "Difícil": "vermelho"}
COR_DESEMPENHO = {"otimo": "verde", "bom": "azul", "regular": "laranja", "baixo": "vermelho"}


def classificar_desempenho(acertos: int, total: int):
    """[5] Mensagem + cor. A regra de classificação fica em logica.py (testável)."""
    mensagem, nivel = logica.classificar_desempenho(acertos, total)
    return mensagem, COR_DESEMPENHO[nivel]


# =====================================================================
# DESENHOS GEOMÉTRICOS  [5]
# =====================================================================
def escrever_espacado(tela: pygame.Surface, conteudo: str, tam: int, cor: str | tuple[int, int, int], centro: tuple[float, float], espaco=2, negrito=False):
    """[5] [3] Texto centralizado com espaço extra entre as letras (usado no nome e nos lemas)."""
    f = fonte(tam, negrito)
    larguras = [f.size(ch)[0] for ch in conteudo]
    total = sum(larguras) + espaco * (len(conteudo) - 1)
    x = centro[0] - total / 2
    for ch, larg in zip(conteudo, larguras):     # [2]
        if ch != " ":
            escrever(tela, ch, tam, cor, (x, centro[1]), negrito, "esq")
        x += larg + espaco
    return total


def desenhar_logo(tela: pygame.Surface, cx: float, topo: float, escala=1.0, fixo=False, formula=True):
    """[5] Símbolo do Pythagora: triângulo retângulo (ângulo reto embaixo à esquerda) com o marcador
    do ângulo reto e o "a²" em âmbar. fixo=True usa as cores da identidade escura (para o cabeçalho,
    que é escuro nos dois temas); caso contrário segue o tema atual."""
    if fixo:
        linha, miolo, marca = _PALETA["logo_linha"], _PALETA["logo_fundo"], _PALETA["logo_marcador"]
    else:
        linha, miolo, marca = _PALETA["azul"], _PALETA["tri_fundo"], _PALETA["marcador"]
    w, h = 66 * escala, 58 * escala
    A, B, Ce = (cx - w / 2, topo + h), (cx + w / 2, topo + h), (cx - w / 2, topo)
    pygame.draw.polygon(tela, miolo, [A, B, Ce])
    pygame.draw.polygon(tela, linha, [A, B, Ce], max(2, int(round(4 * escala))))
    m = 14 * escala
    pygame.draw.lines(tela, marca, False, [(A[0] + m, A[1]), (A[0] + m, A[1] - m), (A[0], A[1] - m)],
                      max(2, int(round(3 * escala))))
    if escala >= 0.8:
        escrever(tela, "a²", int(20 * escala), marca, (cx - w / 2 + w * 0.40, topo + h * 0.62), True, "centro")
        if formula:
            escrever(tela, "a² + b² = c²", max(12, int(13 * escala)), _PALETA["texto"],
                     (cx, topo + h + 14 * escala), False, "centro")


def desenhar_triangulo(tela: pygame.Surface, area: pygame.Rect, oposto: float, adjacente: float, rot_op="", rot_adj="",
                       rot_hip="", theta=None, rot_theta=None,
                       tam_fonte=22, margens=(90, 115, 50, 50)):
    """[5] Desenha um triângulo retângulo proporcional dentro de 'area'.
    O ângulo reto fica embaixo à esquerda e θ (opcional) no vértice direito.
    margens = (esquerda, direita, cima, baixo) reservadas para os rótulos."""
    m_esq, m_dir, m_cima, m_baixo = margens
    w, h = adjacente, oposto
    # evita triângulos "achatados" demais para enxergar
    h = w * max(0.3, min(3.3, h / w))
    esc = min((area.width - m_esq - m_dir) / w, (area.height - m_cima - m_baixo) / h)
    larg, alt = w * esc, h * esc
    x0 = area.x + m_esq + (area.width - m_esq - m_dir - larg) / 2
    y0 = area.y + m_cima + (area.height - m_cima - m_baixo - alt) / 2 + alt
    A, B, C = (x0, y0), (x0 + larg, y0), (x0, y0 - alt)

    pygame.draw.polygon(tela, _PALETA["tri_fundo"], [A, B, C])
    pygame.draw.polygon(tela, _PALETA["tri_linha"], [A, B, C], 3)

    q = 16                                       # marca do ângulo reto
    pygame.draw.lines(tela, _PALETA["marcador"], False,
                      [(x0 + q, y0), (x0 + q, y0 - q), (x0, y0 - q)], 2)

    # rótulos dos lados, em etiquetas para facilitar a leitura
    chip(tela, rot_adj, tam_fonte, _PALETA["azul_esc"], (x0 + larg / 2, y0 + 30), "centro")
    chip(tela, rot_op, tam_fonte, _PALETA["verde"], (x0 - 14, y0 - alt / 2), "dir")
    mx, my = (B[0] + C[0]) / 2, (B[1] + C[1]) / 2
    vx, vy = C[0] - B[0], C[1] - B[1]
    comp = math.hypot(vx, vy)
    nx, ny = vy / comp, -vx / comp               # normal da hipotenusa
    if nx * (mx - x0) + ny * (my - y0) < 0:      # [1] aponta para fora
        nx, ny = -nx, -ny
    desloc = 24 + len(rot_hip) * tam_fonte * 0.28
    chip(tela, rot_hip, tam_fonte, _PALETA["laranja"], (mx + nx * desloc, my + ny * desloc), "centro")
    for ponto in (A, B, C):                      # [2] vértices
        pygame.draw.circle(tela, _PALETA["tri_linha"], (int(ponto[0]), int(ponto[1])), 5)

    # arco do ângulo θ no vértice B
    if theta is not None:                        # [1]
        visual = math.atan2(alt, larg)
        raio = min(42, larg * 0.5, alt * 0.9)
        arco = pygame.Rect(B[0] - raio, B[1] - raio, 2 * raio, 2 * raio)
        pygame.draw.arc(tela, _PALETA["roxo"], arco, math.pi - visual, math.pi, 4)
        rotulo = rot_theta if rot_theta is not None else f"θ = {formatar_numero(theta, 1)}°"
        if rotulo:
            chip(tela, rotulo, tam_fonte, _PALETA["roxo"], (B[0] + 16, B[1] - 22), "esq")


def desenhar_quadrados(tela: pygame.Surface, area: pygame.Rect):
    """[5] Ilustra o Teorema de Pitágoras com quadrados sobre os lados 3, 4 e 5."""
    u = min(area.width / 10, area.height / 11)
    ox, oy = area.centerx - 2 * u, area.centery + 1.5 * u

    def P(x, y):
        return (ox + x * u, oy + y * u)

    quad_b = [P(0, 0), P(4, 0), P(4, 4), P(0, 4)]          # sobre o cateto 4
    quad_c = [P(0, 0), P(0, -3), P(-3, -3), P(-3, 0)]      # sobre o cateto 3
    quad_h = [P(4, 0), P(0, -3), P(3, -7), P(7, -4)]       # sobre a hipotenusa 5
    for pontos, cor in ((quad_b, _PALETA["quad_verde"]), (quad_c, _PALETA["quad_laranja"]),
                        (quad_h, _PALETA["quad_azul"])):
        pygame.draw.polygon(tela, cor, pontos)
        pygame.draw.polygon(tela, _PALETA["tri_linha"], pontos, 2)
    pygame.draw.polygon(tela, _PALETA["painel"], [P(0, 0), P(4, 0), P(0, -3)])
    pygame.draw.polygon(tela, _PALETA["tri_linha"], [P(0, 0), P(4, 0), P(0, -3)], 3)
    escrever(tela, "4² = 16", 20, _PALETA["verde"], P(2, 2), True, "centro")
    escrever(tela, "3² = 9", 20, _PALETA["laranja"], P(-1.5, -1.5), True, "centro")
    escrever(tela, "5² = 25", 20, _PALETA["azul_esc"], P(3.5, -3.5), True, "centro")


# =====================================================================
# COMPONENTES DE INTERFACE  [5]
# =====================================================================
class Botao:
    """[5] Botão com 4 estados (normal, hover, pressionado, desabilitado) e 2 estilos:
      * preenchido (padrão)   -> ação principal / confirmação
      * contorno=True         -> ação secundária (menos destaque)
    'cor' e 'cor_texto' são NOMES de cor do tema (ou RGB) e são resolvidos a cada quadro,
    por isso o botão acompanha a troca de tema na hora. 'icone' opcional: "sol" ou "lua"."""

    def __init__(self, rect: tuple[int, int, int, int] | pygame.Rect, texto: str, cor: str | tuple[int, int, int] ="azul", cor_texto: str | tuple[int, int, int] | None = None, tam=22,
                 ativo=True, contorno=False, icone=None):
        self.rect = pygame.Rect(rect)
        self.texto = texto
        self.cor = cor
        self.cor_texto = cor_texto               # None = automático (legível sobre a cor do botão)
        self.tam = tam
        self.ativo = ativo
        self.contorno = contorno
        self.icone = icone
        self.hover = 0.0                         # 0..1, animado quadro a quadro

    def desenhar(self, tela: pygame.Surface):
        r = self.rect
        sobre = self.ativo and r.collidepoint(pygame.mouse.get_pos())
        apertado = sobre and pygame.mouse.get_pressed()[0]
        self.hover = animar(self.hover, 1.0 if sobre else 0.0)
        if sobre:                                # [1]
            _estado_cursor["mao"] = True

        reserva = 34 if self.icone else 0        # espaço do ícone dentro do botão
        tam = self.tam
        while fonte(tam, True).size(self.texto)[0] > r.w - 16 - reserva and tam > 11:
            tam -= 1                             # [2] ajusta a fonte ao botão

        base = C(self.cor)
        if not self.ativo:                       # desabilitado
            face = pygame.Rect(r.x, r.y, r.w, r.h)
            caixa(tela, pygame.Rect(r.x, r.y + 3, r.w, r.h), escurecer(_PALETA["desab_fundo"], 0.92), 12, com_sombra=False)
            caixa(tela, face, _PALETA["desab_fundo"], 12, com_sombra=False)
            cor_txt, fundo_icone = _PALETA["texto_desab"], _PALETA["desab_fundo"]
        elif self.contorno:                      # secundário
            fundo_icone = lerp_cor(_PALETA["painel"], base, 0.10 + 0.14 * self.hover + (0.10 if apertado else 0))
            face = pygame.Rect(r.x, r.y, r.w, r.h)
            caixa(tela, face, fundo_icone, 12, base, 2, com_sombra=False)
            if self.cor_texto is not None:
                cor_txt = C(self.cor_texto)
            else:
                cor_txt = _PALETA["texto"] if self.cor == "cinza" else base
        else:                                    # primário (preenchido, com "degrau" inferior)
            caixa(tela, pygame.Rect(r.x, r.y + 4, r.w, r.h), escurecer(base, 0.72), 12, com_sombra=False)
            deslocamento = 3 if apertado else -round(2 * self.hover)    # afunda / sobe
            face = pygame.Rect(r.x, r.y + deslocamento, r.w, r.h)
            fundo_icone = lerp_cor(base, escurecer(base, 1.15), self.hover)
            caixa(tela, face, fundo_icone, 12, com_sombra=False)
            cor_txt = C(self.cor_texto) if self.cor_texto is not None else _PALETA["sobre_cor"]

        centro_x = face.centerx
        if self.icone:
            desenhar_icone(tela, self.icone, (face.x + 24, face.centery), cor_txt, 9, fundo_icone)
            centro_x = face.centerx + reserva / 2 - 6
        escrever(tela, self.texto, tam, cor_txt, (centro_x, face.centery), True, "centro")

    def clicou(self, ev: pygame.Event):
        return (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1
                and self.ativo and self.rect.collidepoint(ev.pos))


class CampoTexto:
    """[5] [3] Campo de digitação com brilho de foco, texto de dica e botão ✕ para limpar."""

    def __init__(self, rect: tuple[int, int, int, int] | pygame.Rect, rotulo: str, so_numero=True, max_len=10, dica=""):
        self.rect = pygame.Rect(rect)
        self.rotulo = rotulo
        self.so_numero = so_numero
        self.max_len = max_len
        self.dica = dica
        self.texto = ""
        self.ativo = False

    def cabe(self, texto: str):
        """[5] O texto cabe na caixa (descontando margens e o botão ✕)?"""
        return fonte(24).size(texto)[0] <= self.rect.w - 58

    def area_limpar(self):
        return pygame.Rect(self.rect.right - 34, self.rect.y + 8, 26, self.rect.h - 16)

    def evento(self, ev: pygame.Event):
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.texto and self.area_limpar().collidepoint(ev.pos):   # [1]
                self.texto = ""
                self.ativo = True
            else:
                self.ativo = self.rect.collidepoint(ev.pos)
            return
        
        if ev.type == pygame.KEYDOWN and self.ativo:
            if ev.key == pygame.K_BACKSPACE:
                self.texto = self.texto[:-1]
            elif (ev.unicode and len(self.texto) < self.max_len
                  and (getattr(ev, "sintetico", False) or not _estado_cursor["usar_textinput"])):
                if self.so_numero:
                    if ev.unicode in "0123456789,." and self.cabe(self.texto + ev.unicode):
                        self.texto += ev.unicode
                elif ev.unicode.isprintable() and self.cabe(self.texto + ev.unicode):
                    self.texto += ev.unicode
            return
        
        if ev.type == getattr(pygame, "TEXTINPUT", None) and self.ativo:
            if not self.so_numero:               # teclado do sistema (celular)
                candidato = (self.texto + ev.text)[: self.max_len]
                if self.cabe(candidato):
                    self.texto = candidato

    def desenhar(self, tela: pygame.Surface):
        escrever(tela, self.rotulo, 18, _PALETA["azul_esc"] if self.ativo else _PALETA["cinza"],
                 (self.rect.x + 2, self.rect.y - 13), True)
        if self.ativo:                           # brilho de foco
            caixa(tela, self.rect.inflate(10, 10), lerp_cor(_PALETA["bg"], _PALETA["azul"], 0.30), 14, com_sombra=False)
        caixa(tela, self.rect, _PALETA["campo"], 10, _PALETA["azul"] if self.ativo else _PALETA["borda_forte"], 2, com_sombra=False)
        if self.texto:
            visivel = self.texto
            while len(visivel) > 1 and not self.cabe(visivel):
                visivel = visivel[1:]                    # texto antigo longo: mostra o final
            r = escrever(tela, visivel, 24, _PALETA["texto"], (self.rect.x + 12, self.rect.centery))
            lim = self.area_limpar()
            pygame.draw.circle(tela, _PALETA["trilho"], lim.center, 11)
            cx, cy = lim.center
            pygame.draw.line(tela, _PALETA["cinza"], (cx - 4, cy - 4), (cx + 4, cy + 4), 2)
            pygame.draw.line(tela, _PALETA["cinza"], (cx - 4, cy + 4), (cx + 4, cy - 4), 2)
        else:
            r = None
            if self.dica and not self.ativo:     # [1] texto de dica
                escrever(tela, self.dica, 20, _PALETA["texto_dica"], (self.rect.x + 12, self.rect.centery))
        if self.ativo:
            _estado_cursor["periodico"] = 250   # pede redesenho p/ o cursor piscar
        if self.ativo and (pygame.time.get_ticks() // 500) % 2 == 0:   # cursor piscando
            x = r.right + 2 if r else self.rect.x + 12
            pygame.draw.line(tela, _PALETA["texto"], (x, self.rect.y + 9), (x, self.rect.bottom - 9), 2)


def alternar_foco(campos: list[CampoTexto], passo=1):
    """[5] Passa o foco para o próximo campo (tecla TAB)."""
    atual = -1
    for i, c in enumerate(campos):               # [2]
        if c.ativo:
            atual = i
        c.ativo = False
    campos[(atual + passo) % len(campos)].ativo = True


# =====================================================================
# TELAS DO OBJETO DE APRENDIZAGEM
# =====================================================================
class Tela:
    """[5] Classe base: toda tela sabe tratar eventos e se desenhar."""
    titulo = ""

    def __init__(self, app: App):
        self.app = app

    def evento(self, ev: pygame.Event):
        pass

    def desenhar(self, tela: pygame.Surface):
        pass

    def campo_ativo(self):
        """[5] Devolve o campo de texto com foco (ou None); usado pelo teclado na tela."""
        candidatos = list(getattr(self, "campos", [])) + [getattr(self, "campo", None)]
        for c in candidatos:
            if c is not None and c.ativo:
                return c
        return None


# ---------------------------------------------------------------------
# TELA: NOME DO ESTUDANTE
# ---------------------------------------------------------------------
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
def desenhar_blocos(tela: pygame.Surface, blocos: tuple[str, str], x: float, y: float, larg: int):
    """[5] [2] Desenha uma lista de blocos de texto: ('p', parágrafo) ou ('f', fórmula)."""
    for tipo, conteudo in blocos:
        if tipo == "p":
            for linha in quebrar_texto(conteudo, fonte(22), larg):
                escrever(tela, linha, 22, _PALETA["texto"], (x, y), False, "topo")
                y += 30
            y += 12
        else:
            r = pygame.Rect(x, y, larg, 56)
            caixa(tela, r, _PALETA["dica_fundo"], 12, _PALETA["laranja"])
            tam = 30
            while fonte(tam, True).size(conteudo)[0] > larg - 24 and tam > 14:
                tam -= 1                          # [2] reduz até caber
            escrever(tela, conteudo, tam, _PALETA["azul_esc"], r.center, True, "centro")
            y += 72
    return y


# [4] Lista de páginas: cada item é um dicionário com título, blocos e visual
PAGINAS_TEORIA = [
    {"titulo": "Triângulo retângulo",
     "blocos": [("p", "É o triângulo que possui um ângulo de 90°."),
                ("p", "Os lados que formam o ângulo reto são os CATETOS."),
                ("p", "O lado oposto ao ângulo reto (e o maior de todos) é a HIPOTENUSA.")],
     "visual": "triangulo"},
    {"titulo": "Teorema de Pitágoras",
     "blocos": [("p", "Em todo triângulo retângulo:"),
                ("f", "a² = b² + c²"),
                ("p", "O quadrado da hipotenusa é igual à soma dos quadrados dos catetos."),
                ("p", "Exemplo: 3² + 4² = 9 + 16 = 25 = 5²  (terna 3, 4, 5).")],
     "visual": "quadrados"},
    {"titulo": "Razões trigonométricas",
     "blocos": [("p", "Para um ângulo agudo θ:"),
                ("f", "sen θ = oposto ÷ hipotenusa"),
                ("f", "cos θ = adjacente ÷ hipotenusa"),
                ("f", "tg θ = oposto ÷ adjacente"),
                ("p", "Para lembrar: SOH - CAH - TOA.")],
     "visual": "razoes"},
    {"titulo": "Conexão entre os dois assuntos",
     "blocos": [("f", "sen²θ + cos²θ = 1"),
                ("p", "Essa relação fundamental nasce do próprio Teorema de Pitágoras: "
                      "basta dividir b² + c² = a² por a²."),
                ("p", "Com hipotenusa 1, o cateto oposto vale sen θ e o adjacente vale cos θ.")],
     "visual": "conexao"},
]


class TelaTeoria(Tela):
    titulo = "Teoria"

    def __init__(self, app: App):
        super().__init__(app)
        self.pagina = 0
        larg_pontos = (len(PAGINAS_TEORIA) - 1) * 24 + 14      # os pontinhos ficam entre os botões
        r_ant, r_prox = grupo_centralizado([150, 150], 628, espaco=larg_pontos + 48)
        self.btn_ant = Botao(r_ant, "← Anterior", "cinza", contorno=True)
        self.btn_prox = Botao(r_prox, "Próxima →", "azul")

    def mudar(self, passo: int):
        self.pagina = max(0, min(len(PAGINAS_TEORIA) - 1, self.pagina + passo))

    def evento(self, ev: pygame.Event):
        if self.btn_ant.clicou(ev):
            self.mudar(-1)
        elif self.btn_prox.clicou(ev):
            self.mudar(1)
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_LEFT:
                self.mudar(-1)
            elif ev.key in (pygame.K_RIGHT, pygame.K_RETURN):
                self.mudar(1)

    def desenhar(self, tela: pygame.Surface):
        pag = PAGINAS_TEORIA[self.pagina]
        escrever(tela, f"Página {self.pagina + 1} de {len(PAGINAS_TEORIA)}", 18, _PALETA["cinza"], (40, 92))
        escrever(tela, pag["titulo"], 32, _PALETA["titulo"], (40, 124), True)
        desenhar_blocos(tela, pag["blocos"], 40, 170, 440)

        area = pygame.Rect(510, 90, 450, 520)
        caixa(tela, area, _PALETA["painel"], RAIO_CARTAO)
        visual = pag["visual"]
        if visual == "triangulo":                        # [1]
            desenhar_triangulo(tela, area, 3, 4, "cateto", "cateto", "hipotenusa")
        elif visual == "quadrados":
            desenhar_quadrados(tela, area)
        elif visual == "razoes":
            desenhar_triangulo(tela, area, 3, 4, "oposto", "adjacente", "hipotenusa",
                               theta=36.87, rot_theta="θ")
        else:
            ang = 35
            desenhar_triangulo(tela, area, math.sin(math.radians(ang)),
                               math.cos(math.radians(ang)), "sen θ", "cos θ", "1",
                               theta=ang, rot_theta="θ")

        self.btn_ant.ativo = self.pagina > 0
        self.btn_prox.ativo = self.pagina < len(PAGINAS_TEORIA) - 1
        self.btn_ant.desenhar(tela)
        self.btn_prox.desenhar(tela)
        for i in range(len(PAGINAS_TEORIA)):             # [2] bolinhas de página
            cor = _PALETA["azul"] if i == self.pagina else _PALETA["borda_forte"]
            pygame.draw.circle(tela, cor, (500 - 12 * (len(PAGINAS_TEORIA) - 1) + i * 24, 652), 7)


# ---------------------------------------------------------------------
# TELAS: CALCULADORAS (Pitágoras e Trigonometria)
# ---------------------------------------------------------------------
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


class TelaPitagoras(TelaCalculadora):
    titulo = "Pitágoras"
    MODOS = [
        ("Descobrir a hipotenusa", ["Cateto 1", "Cateto 2"]),
        ("Descobrir um cateto", ["Hipotenusa", "Cateto conhecido"]),
        ("É triângulo retângulo?", ["Lado 1", "Lado 2", "Lado 3"]),
    ]

    def processar(self, modo: int, v):
        fn = formatar_numero
        if modo == 0:                                    # [1] if / elif / else
            b, c = v
            a = calcular_hipotenusa(b, c)
            return {"linhas": [
                (f"a² = {fn(b)}² + {fn(c)}²", "texto", False),
                (f"a² = {fn(b ** 2)} + {fn(c ** 2)} = {fn(b ** 2 + c ** 2)}", "texto", False),
                (f"Hipotenusa a = {fn(a)}", "verde", True)],
                "tri": dict(oposto=c, adjacente=b, rot_op=fn(c), rot_adj=fn(b),
                            rot_hip=fn(a))}, ""
        elif modo == 1:
            h, b = v
            c = calcular_cateto(h, b)
            if c is None:                                # [1] triângulo impossível
                return None, "Impossível! A hipotenusa precisa ser o MAIOR lado."
            return {"linhas": [
                (f"c² = {fn(h)}² − {fn(b)}² = {fn(h ** 2 - b ** 2)}", "texto", False),
                (f"Cateto que faltava c = {fn(c)}", "verde", True)],
                "tri": dict(oposto=c, adjacente=b, rot_op=fn(c), rot_adj=fn(b),
                            rot_hip=fn(h))}, ""
        else:
            menor, medio, maior = sorted(v)              # [4]
            soma, quad = menor ** 2 + medio ** 2, maior ** 2
            if eh_triangulo_retangulo(*v):
                return {"linhas": [
                    (f"{fn(menor)}² + {fn(medio)}² = {fn(soma)}", "texto", False),
                    (f"{fn(maior)}² = {fn(quad)}", "texto", False),
                    ("SIM! Formam um triângulo retângulo.", "verde", True)],
                    "tri": dict(oposto=medio, adjacente=menor, rot_op=fn(medio),
                                rot_adj=fn(menor), rot_hip=fn(maior))}, ""
            return {"linhas": [
                (f"{fn(menor)}² + {fn(medio)}² = {fn(soma)}", "texto", False),
                (f"{fn(maior)}² = {fn(quad)}", "texto", False),
                ("As somas são diferentes.", "texto", False),
                ("NÃO formam um triângulo retângulo.", "vermelho", True)],
                "tri": None}, ""


class TelaTrigonometria(TelaCalculadora):
    titulo = "Trigonometria"
    MODOS = [
        ("Tenho os catetos → sen, cos, tg", ["Cateto oposto ao ângulo", "Cateto adjacente ao ângulo"]),
        ("Tenho o ângulo e a hipotenusa", ["Ângulo agudo (graus)", "Hipotenusa"]),
    ]

    def processar(self, modo: int, v):
        fn = formatar_numero
        if modo == 0:
            oposto, adjacente = v
            r = calcular_razoes(oposto, adjacente)
            return {"linhas": [
                (f"Hipotenusa = {fn(r['hipotenusa'])}", "texto", False),
                (f"seno = {fn(r['seno'], 4)}", "texto", False),
                (f"cosseno = {fn(r['cosseno'], 4)}", "texto", False),
                (f"tangente = {fn(r['tangente'], 4)}", "texto", False),
                (f"Ângulo ≈ {fn(r['angulo'], 1)}°", "verde", True)],
                "tri": dict(oposto=oposto, adjacente=adjacente, rot_op=fn(oposto),
                            rot_adj=fn(adjacente), rot_hip=fn(r["hipotenusa"]),
                            theta=r["angulo"])}, ""
        angulo, h = v
        if angulo >= 90:                                 # [1] só ângulo agudo
            return None, "Em um triângulo retângulo o ângulo agudo é menor que 90°."
        oposto, adjacente = lados_por_angulo(angulo, h)
        return {"linhas": [
            (f"Cateto oposto = h·sen({fn(angulo, 1)}°) = {fn(oposto)}", "texto", False),
            (f"Cateto adjacente = h·cos({fn(angulo, 1)}°) = {fn(adjacente)}", "texto", False)],
            "tri": dict(oposto=oposto, adjacente=adjacente, rot_op=fn(oposto),
                        rot_adj=fn(adjacente), rot_hip=fn(h), theta=angulo)}, ""


# ---------------------------------------------------------------------
# TELA: TABELA DE ÂNGULOS NOTÁVEIS (matriz)
# ---------------------------------------------------------------------
class TelaTabela(Tela):
    titulo = "Ângulos notáveis"

    def desenhar(self, tela: pygame.Surface):
        matriz = tabela_angulos_notaveis()               # [4] matriz 3x4
        cabecalho = ["Ângulo", "seno", "cosseno", "tangente"]
        x0, y0, larg_col, alt_lin = 120, 86, 190, 46
        caixa(tela, pygame.Rect(x0, y0, larg_col * 4, alt_lin), _PALETA["tabela_cab"], 10)
        for j, titulo in enumerate(cabecalho):           # [2]
            escrever(tela, titulo, 22, _PALETA["branco_fixo"], (x0 + j * larg_col + larg_col / 2,
                                                y0 + alt_lin / 2), True, "centro")
        for i, linha in enumerate(matriz):               # [2] linhas
            y = y0 + (i + 1) * alt_lin
            pygame.draw.rect(tela, _PALETA["painel"] if i % 2 == 0 else _PALETA["trilho"],
                             (x0, y, larg_col * 4, alt_lin))
            for j, valor in enumerate(linha):            # [2] colunas
                txt = f"{valor}°" if j == 0 else formatar_numero(valor, 4)   # [1]
                escrever(tela, txt, 22, _PALETA["texto"], (x0 + j * larg_col + larg_col / 2,
                                                y + alt_lin / 2), j == 0, "centro")
        pygame.draw.rect(tela, _PALETA["borda_forte"],
                         (x0, y0, larg_col * 4, alt_lin * 4), 2, border_radius=10)

        # um triângulo de hipotenusa 1 para cada ângulo
        for i, linha in enumerate(matriz):
            ang, seno, cosseno, _ = linha
            cartao = pygame.Rect(60 + i * 300, 290, 280, 270)
            caixa(tela, cartao, _PALETA["painel"], RAIO_CARTAO)
            escrever(tela, f"θ = {ang}°  (hipotenusa = 1)", 19, _PALETA["titulo"],
                     (cartao.centerx, cartao.y + 22), True, "centro")
            desenhar_triangulo(
                tela, pygame.Rect(cartao.x, cartao.y + 36, cartao.w, cartao.h - 36),
                seno, cosseno, formatar_numero(seno, 3), formatar_numero(cosseno, 3),
                "1", theta=ang, rot_theta="", tam_fonte=18, margens=(72, 40, 24, 34))

        for i, l in enumerate(quebrar_texto(
                "Note: sen(30°) = cos(60°) e sen(60°) = cos(30°). "
                "São ângulos complementares!  O cateto oposto vale sen θ (verde) "
                "e o adjacente vale cos θ (azul).", fonte(20), 860)):
            escrever(tela, l, 20, _PALETA["texto"], (60, 590 + i * 28), False, "topo")


# ---------------------------------------------------------------------
# TELA: EXPLORADOR DE TERNAS PITAGÓRICAS
# ---------------------------------------------------------------------
class TelaTernas(Tela):
    titulo = "Ternas pitagóricas"
    Y_TAB, ALT_LIN = 220, 40

    def __init__(self, app: App):
        super().__init__(app)
        self.limite = 20
        self.sel = 0
        self.scroll = 0
        self.arrasto = None      # (y inicial, rolagem inicial) durante um toque/arrasto
        self.moveu = False
        # grupo [-10][-1][ valor ][+1][+10] centralizado na coluna da tabela (x 40..500)
        r = grupo_centralizado([62, 62, 92, 62, 62], 108, altura=44, x0=40, area=460, espaco=10)
        self.rect_valor = r[2]
        self.passos = [Botao(r[k], t, "azul", tam=20, contorno=True)
                       for k, t in zip((0, 1, 3, 4), ["-10", "-1", "+1", "+10"])]
        self.gerar()

    @property
    def visiveis(self):
        return (680 - self.Y_TAB) // self.ALT_LIN

    def gerar(self):
        self.limite = max(5, min(100, self.limite))
        self.ternas = gerar_ternas_pitagoricas(self.limite)   # [4] matriz Nx3
        self.sel = min(self.sel, len(self.ternas) - 1)
        self.ajustar_scroll()

    def ajustar_scroll(self):
        if self.sel < self.scroll:                       # [1]
            self.scroll = self.sel
        elif self.sel >= self.scroll + self.visiveis:
            self.scroll = self.sel - self.visiveis + 1
        self.scroll = max(0, min(self.scroll, max(0, len(self.ternas) - self.visiveis)))

    def evento(self, ev: pygame.Event):
        for botao, delta in zip(self.passos, (-10, -1, 1, 10)):
            if botao.clicou(ev):
                self.limite += delta
                self.gerar()
        if ev.type == pygame.MOUSEWHEEL:
            self.scroll -= ev.y * 2
            self.ajustar_scroll_limites()
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            x, y = ev.pos
            if 40 <= x <= 500 and self.Y_TAB <= y < self.Y_TAB + self.visiveis * self.ALT_LIN:
                self.arrasto = (y, self.scroll)          # começa toque/arrasto na tabela
                self.moveu = False
        elif ev.type == pygame.MOUSEMOTION and self.arrasto:
            y0, scroll0 = self.arrasto
            if abs(ev.pos[1] - y0) > 8:                  # [1] passou de um simples toque
                self.moveu = True
            if self.moveu:
                self.scroll = scroll0 - round((ev.pos[1] - y0) / self.ALT_LIN)
                self.ajustar_scroll_limites()
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and self.arrasto:
            if not self.moveu:                           # toque simples = seleciona a linha
                idx = self.scroll + (ev.pos[1] - self.Y_TAB) // self.ALT_LIN
                if 0 <= idx < len(self.ternas):
                    self.sel = idx
            self.arrasto = None
        elif ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_DOWN:
                self.sel = min(len(self.ternas) - 1, self.sel + 1)
                self.ajustar_scroll()
            elif ev.key == pygame.K_UP:
                self.sel = max(0, self.sel - 1)
                self.ajustar_scroll()

    def ajustar_scroll_limites(self):
        self.scroll = max(0, min(self.scroll, max(0, len(self.ternas) - self.visiveis)))

    def desenhar(self, tela: pygame.Surface):
        escrever(tela, "Hipotenusa máxima", 22, _PALETA["titulo"], (270, 92), True, "centro")
        for b in self.passos:
            b.desenhar(tela)
        caixa(tela, self.rect_valor, _PALETA["campo"], 10, _PALETA["borda_forte"], 2, com_sombra=False)
        escrever(tela, str(self.limite), 26, _PALETA["azul_esc"], self.rect_valor.center, True, "centro")
        escrever(tela, f"{len(self.ternas)} ternas com hipotenusa ≤ {self.limite}", 18, _PALETA["texto"],
                 (270, 168), False, "centro")

        # tabela com rolagem
        centros = [80, 190, 310, 430]
        caixa(tela, pygame.Rect(40, self.Y_TAB - 36, 460, 34), _PALETA["tabela_cab"], 8)
        for cx, t in zip(centros, ["#", "cateto", "cateto", "hipotenusa"]):
            escrever(tela, t, 18, _PALETA["branco_fixo"], (cx, self.Y_TAB - 19), True, "centro")
        clip = pygame.Rect(40, self.Y_TAB, 460, self.visiveis * self.ALT_LIN)
        tela.set_clip(clip)
        for k in range(self.scroll, min(len(self.ternas), self.scroll + self.visiveis + 1)):
            a, b, c = self.ternas[k]
            y = self.Y_TAB + (k - self.scroll) * self.ALT_LIN
            cor_fundo = _PALETA["sel_linha"] if k == self.sel else (_PALETA["painel"] if k % 2 == 0 else _PALETA["trilho"])
            if k != self.sel and pygame.Rect(40, y, 460, self.ALT_LIN).collidepoint(pygame.mouse.get_pos()):
                cor_fundo = _PALETA["hover_linha"]
                _estado_cursor["mao"] = True
            pygame.draw.rect(tela, cor_fundo, (40, y, 460, self.ALT_LIN))
            for cx, valor in zip(centros, [k + 1, a, b, c]):
                escrever(tela, str(valor), 19, _PALETA["texto"], (cx, y + self.ALT_LIN / 2),
                         k == self.sel, "centro")
        tela.set_clip(None)
        if len(self.ternas) > self.visiveis:             # [1] barra de rolagem
            trilho = pygame.Rect(506, self.Y_TAB, 8, clip.height)
            pygame.draw.rect(tela, _PALETA["trilho"], trilho, border_radius=4)
            prop = self.visiveis / len(self.ternas)
            alt_barra = max(30, clip.height * prop)
            pos = clip.y + (clip.height - alt_barra) * self.scroll / (len(self.ternas) - self.visiveis)
            pygame.draw.rect(tela, _PALETA["cinza"], (506, pos, 8, alt_barra), border_radius=4)

        # painel do triângulo selecionado
        a, b, c = self.ternas[self.sel]
        painel = pygame.Rect(540, 90, 420, 440)
        caixa(tela, painel, _PALETA["painel"], RAIO_CARTAO)
        escrever(tela, f"Terna ({a}, {b}, {c})", 26, _PALETA["titulo"], (painel.centerx, painel.y + 30), True, "centro")
        desenhar_triangulo(tela, pygame.Rect(painel.x, painel.y + 50, painel.w, painel.h - 100),
                           b, a, str(b), str(a), str(c))
        escrever(tela, f"{a}² + {b}² = {a * a} + {b * b} = {c * c} = {c}²", 22, _PALETA["verde"],
                 (painel.centerx, painel.bottom - 28), True, "centro")
        if [3, 4, 5] in self.ternas and [6, 8, 10] in self.ternas:     # [1] + [4]
            caixa(tela, pygame.Rect(540, 550, 420, 120), _PALETA["dica_fundo"], 16, _PALETA["laranja"])
            for i, l in enumerate(quebrar_texto(
                    "Curiosidade: (6, 8, 10) é o dobro de (3, 4, 5). Múltiplos de uma "
                    "terna também são ternas!", fonte(20), 380)):
                escrever(tela, l, 20, _PALETA["texto"], (560, 575 + i * 28), False, "topo")


# ---------------------------------------------------------------------
# TELA: QUIZ
# ---------------------------------------------------------------------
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


class TecladoVirtual:
    """[5] [4] Teclado numérico na tela, para celulares/tablets sem teclado físico.
    Gera os MESMOS eventos de teclado que o teclado real (marcados como 'sintetico'),
    então nenhuma tela precisa saber se a entrada veio do toque ou do teclado."""
    ALTURA = 144
    TECLAS = [["1", "2", "3", "4", "5", "6", "7"],
              ["8", "9", "0", ",", "Apagar", "Próx.", "OK"]]

    def __init__(self, app: App):
        self.app = app
        self.rect = pygame.Rect(0, ALTURA_JANELA - RODAPE - self.ALTURA, LARGURA_JANELA, self.ALTURA)
        self.botoes: list[Botao] = []
        for l, linha in enumerate(self.TECLAS):          # [2]
            for c, rotulo in enumerate(linha):
                cor = {"OK": "verde", "Apagar": "laranja", "Próx.": "cinza"}.get(rotulo, "azul")
                rect = pygame.Rect(56 + c * 128, self.rect.y + 12 + l * 60, 120, 52)
                self.botoes.append(Botao(rect, rotulo, cor, tam=24))

    def desenhar(self, tela: pygame.Surface):
        pygame.draw.rect(tela, _PALETA["teclado"], self.rect)
        pygame.draw.line(tela, _PALETA["teclado_linha"], self.rect.topleft, self.rect.topright, 2)
        for b in self.botoes:
            b.desenhar(tela)

    def evento(self, ev: pygame.Event):
        """Retorna True se o evento aconteceu sobre o teclado (e foi consumido)."""
        if not hasattr(ev, "pos") or not self.rect.collidepoint(ev.pos):
            return False
        for b in self.botoes:
            if b.clicou(ev):
                self.enviar(b.texto)
        return True

    def enviar(self, rotulo: str):
        if rotulo == "Apagar":                           # [1]
            tecla, caractere = pygame.K_BACKSPACE, "\x08"
        elif rotulo == "Próx.":
            tecla, caractere = pygame.K_TAB, "\t"
        elif rotulo == "OK":
            tecla, caractere = pygame.K_RETURN, "\r"
        else:
            tecla, caractere = 0, rotulo
        self.app.tela_atual.evento(
            pygame.event.Event(pygame.KEYDOWN, key=tecla, unicode=caractere, sintetico=True))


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


TELAS = {
    "nome": TelaNome, "menu": TelaMenu, "teoria": TelaTeoria,
    "pitagoras": TelaPitagoras, "trigonometria": TelaTrigonometria,
    "tabela": TelaTabela, "ternas": TelaTernas, "quiz": TelaQuiz,
    "historico": TelaHistorico,
    "configuracao": TelaConfig,
    "perfil": TelaPerfil,
}


DICAS = {
    "nome": "ENTER para começar",
    "menu": "Clique em um cartão ou aperte o número  ·  P: perfil  ·  C: configurações",
    "teoria": "← → navegam entre as páginas  ·  ESC volta ao menu",
    "pitagoras": "TAB muda de campo  ·  ENTER calcula  ·  ESC volta ao menu",
    "trigonometria": "TAB muda de campo  ·  ENTER calcula  ·  ESC volta ao menu",
    "tabela": "ESC volta ao menu",
    "ternas": "↑ ↓, roda do mouse ou arrastar para navegar  ·  toque numa linha para ver o triângulo",
    "quiz": "ENTER confirma a resposta  ·  você tem 2 tentativas por questão",
    "historico": "O histórico é salvo automaticamente",
    "configuracao": "As escolhas são salvas automaticamente",
    "perfil": "ENTER salva o nome  ·  o progresso é salvo automaticamente  ·  ESC volta ao menu",
}
TITULOS_ESPECIAIS = {"nome": "Bem-vindo(a)", "menu": "Pythagora"}
LEGENDA_CABECALHO = {"menu": "MENU PRINCIPAL"}      # legenda pequena acima do título (padrão: nome do jogo)
IDLE_FPS = 20                # quando nada muda na tela, o laço só verifica eventos
FPS_SEGUNDO_PLANO = 5        # janela sem foco / app em segundo plano


def _eventos(*nomes: str):
    """[5] Conjunto de tipos de evento que existem nesta versão do pygame."""
    return {getattr(pygame, n) for n in nomes if hasattr(pygame, n)}


EV_FOCO_PERDIDO = _eventos("WINDOWFOCUSLOST", "APP_WILLENTERBACKGROUND")
EV_FOCO_GANHO = _eventos("WINDOWFOCUSGAINED", "APP_DIDENTERFOREGROUND")
EV_TOQUE = _eventos("FINGERDOWN")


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
        self.teclado = TecladoVirtual(self)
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
    def teclado_visivel(self):
        campo = self.tela_atual.campo_ativo()
        return self.modo_toque and campo is not None and campo.so_numero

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
        elif self.teclado_visivel() and self.teclado.evento(ev):
            pass                                         # teclado na tela consumiu o toque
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
        if self.teclado_visivel():
            self.teclado.desenhar(self.janela)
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
