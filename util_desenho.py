# -*- coding: utf-8 -*-
"""Funções utilitárias de desenho, tema, fontes, animações e ícones."""

import math
import pygame

import configuracao
import logica
import progresso
import tema
from logica import formatar_numero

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


