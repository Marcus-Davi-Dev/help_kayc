# -*- coding: utf-8 -*-
"""
Sistema central de temas do Pythagora (SEM pygame: testável em qualquer lugar).

Toda cor da interface vem daqui. A interface só usa NOMES de cores ("painel", "azul", "texto"...);
o valor RGB depende do tema ativo. As duas paletas têm exatamente as mesmas chaves.

Identidade (tema escuro = referência visual do projeto): fundo azul-grafite #111827, triângulo
azul #60A5FA, marcador do ângulo reto e XP em âmbar #FBBF24, lema em azul claro #93C5FD.
O tema claro mantém as mesmas famílias de cor (azul + âmbar), em tons mais fortes para dar
contraste sobre fundo claro.
"""

TEMAS = ("claro", "escuro")
TEMA_PADRAO = "claro"
ROTULOS = {"claro": "Claro", "escuro": "Escuro"}

# Cores que NÃO mudam com o tema (superfícies que são escuras nos dois temas: cabeçalho, banner)
FIXOS = {
    "branco_fixo": (255, 255, 255),
    "logo_linha": (96, 165, 250),      # azul do triângulo do logotipo
    "logo_fundo": (21, 37, 74),        # miolo do triângulo do logotipo
    "logo_marcador": (251, 191, 36),   # âmbar: ângulo reto e a²
}

PALETAS = {
    "claro": {
        # fundo da janela
        "fundo_topo": (247, 249, 254), "fundo_base": (232, 238, 250), "bg": (244, 247, 252),
        "fundo_deco": (226, 234, 248), "fundo_deco_borda": (214, 224, 243),
        # cabeçalho e rodapé
        "cab_topo": (40, 60, 105), "cab_base": (27, 42, 73), "cab_legenda": (150, 180, 235),
        "chip": (58, 78, 128), "chip_hover": (74, 96, 150),
        "rodape_fundo": (233, 238, 248), "rodape_linha": (205, 214, 232),
        # painéis e campos
        "painel": (255, 255, 255), "painel_sutil": (244, 247, 252), "campo": (255, 255, 255),
        "borda_cartao": (214, 221, 236), "borda_forte": (190, 198, 215), "borda_suave": (205, 214, 232),
        "trilho": (226, 232, 243), "divisoria": (222, 229, 242),
        "teclado": (236, 241, 251), "teclado_linha": (190, 200, 222),
        "dica_fundo": (255, 244, 222),
        "sel_linha": (255, 232, 190), "hover_linha": (228, 240, 255),
        "tabela_cab": (27, 42, 73), "badge": (27, 42, 73), "banner": (27, 42, 73),
        # textos
        "texto": (33, 41, 60), "titulo": (27, 42, 73), "cinza": (95, 106, 128),
        "texto_desab": (105, 113, 130), "texto_dica": (120, 128, 146),
        "desab_fundo": (214, 219, 228),
        "sobre_cor": (255, 255, 255), "texto_sobre_xp": (27, 42, 73),
        # acentos
        "azul": (37, 99, 235), "azul_esc": (30, 64, 175), "laranja": (184, 88, 0),
        "verde": (21, 128, 61), "vermelho": (200, 35, 35), "roxo": (109, 40, 217),
        "ciano": (14, 116, 144), "rosa": (205, 35, 110), "indigo": (79, 70, 229),
        "xp": (245, 158, 11), "xp_brilho": (253, 211, 119),
        # diagramas do triângulo
        "tri_fundo": (214, 230, 255), "tri_linha": (27, 42, 73), "marcador": (184, 88, 0),
        "quad_verde": (190, 235, 205), "quad_laranja": (255, 226, 180), "quad_azul": (200, 220, 255),
        "sombra": (20, 30, 60),
    },
    "escuro": {
        "fundo_topo": (17, 24, 39), "fundo_base": (12, 18, 30), "bg": (17, 24, 39),
        "fundo_deco": (22, 31, 48), "fundo_deco_borda": (32, 43, 64),
        "cab_topo": (36, 48, 70), "cab_base": (28, 38, 58), "cab_legenda": (147, 197, 253),
        "chip": (51, 65, 95), "chip_hover": (67, 84, 120),
        "rodape_fundo": (22, 30, 45), "rodape_linha": (55, 65, 81),
        "painel": (31, 41, 55), "painel_sutil": (22, 30, 45), "campo": (17, 24, 39),
        "borda_cartao": (55, 65, 81), "borda_forte": (75, 85, 99), "borda_suave": (55, 65, 81),
        "trilho": (55, 65, 81), "divisoria": (55, 65, 81),
        "teclado": (24, 33, 48), "teclado_linha": (55, 65, 81),
        "dica_fundo": (52, 44, 26),
        "sel_linha": (74, 60, 28), "hover_linha": (40, 55, 82),
        "tabela_cab": (30, 58, 138), "badge": (17, 24, 39), "banner": (30, 41, 59),
        "texto": (243, 244, 246), "titulo": (255, 255, 255), "cinza": (156, 163, 175),
        "texto_desab": (140, 150, 168), "texto_dica": (122, 130, 145),
        "desab_fundo": (45, 55, 72),
        "sobre_cor": (17, 24, 39), "texto_sobre_xp": (17, 24, 39),
        "azul": (96, 165, 250), "azul_esc": (147, 197, 253), "laranja": (251, 146, 60),
        "verde": (52, 211, 153), "vermelho": (248, 113, 113), "roxo": (167, 139, 250),
        "ciano": (34, 211, 238), "rosa": (244, 114, 182), "indigo": (129, 140, 248),
        "xp": (251, 191, 36), "xp_brilho": (253, 230, 138),
        "tri_fundo": (21, 37, 74), "tri_linha": (96, 165, 250), "marcador": (251, 191, 36),
        "quad_verde": (16, 70, 52), "quad_laranja": (80, 52, 20), "quad_azul": (30, 58, 100),
        "sombra": (0, 0, 0),
    },
}

# Pares (texto, fundo, razão mínima) que precisam ter contraste suficiente (WCAG):
# 4.5 para texto normal; 3.0 para texto grande/negrito (botões, números grandes).
PARES_CONTRASTE = [
    ("texto", "painel", 4.5), ("texto", "bg", 4.5), ("texto", "painel_sutil", 4.5),
    ("texto", "dica_fundo", 4.5), ("texto", "sel_linha", 4.5), ("texto", "hover_linha", 4.5),
    ("titulo", "painel", 4.5), ("titulo", "bg", 4.5),
    ("cinza", "painel", 4.5), ("cinza", "bg", 4.5), ("cinza", "painel_sutil", 4.5),
    ("texto_dica", "campo", 3.0), ("texto_desab", "desab_fundo", 3.0),
    ("azul_esc", "painel", 4.5), ("azul_esc", "bg", 4.5),
    ("verde", "painel", 4.5), ("vermelho", "painel", 4.5), ("azul", "painel", 4.5),
    ("roxo", "painel", 4.5), ("laranja", "painel", 4.5), ("indigo", "painel", 4.5),
    ("xp", "painel", 1.8),    # a barra de XP é um elemento gráfico (o texto usa outra cor)
    ("verde", "quad_verde", 3.0), ("laranja", "quad_laranja", 3.0), ("azul_esc", "quad_azul", 3.0),
    ("azul", "tri_fundo", 3.0), ("tri_linha", "tri_fundo", 3.0), ("marcador", "tri_fundo", 3.0),
    ("texto", "tri_fundo", 4.5),
    ("sobre_cor", "azul", 4.5), ("sobre_cor", "verde", 4.5), ("sobre_cor", "vermelho", 4.5),
    ("sobre_cor", "laranja", 4.5), ("sobre_cor", "roxo", 4.5), ("sobre_cor", "cinza", 4.5),
    ("sobre_cor", "indigo", 4.5), ("sobre_cor", "ciano", 4.5), ("sobre_cor", "rosa", 4.5),
    ("texto_sobre_xp", "xp", 4.5),
    ("branco_fixo", "tabela_cab", 4.5), ("branco_fixo", "banner", 4.5), ("branco_fixo", "badge", 4.5),
    ("branco_fixo", "cab_base", 4.5), ("branco_fixo", "cab_topo", 4.5), ("branco_fixo", "chip", 4.5),
    ("cab_legenda", "cab_base", 3.0),
]


def _canal(c: float):
    c = c / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminancia(rgb: tuple[int, int, int]):
    r, g, b = (_canal(c) for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(c1: tuple[int, int, int], c2: tuple[int, int, int]):
    """Razão de contraste WCAG entre duas cores RGB (1 a 21)."""
    a, b = luminancia(c1), luminancia(c2)
    claro, escuro = max(a, b), min(a, b)
    return (claro + 0.05) / (escuro + 0.05)


def paleta(nome: str):
    """Paleta completa (tema + cores fixas). Nome inválido volta ao tema padrão."""
    base = PALETAS.get(nome, PALETAS[TEMA_PADRAO])
    completa = dict(base)
    completa.update(FIXOS)
    return completa


def alternar(nome: str):
    """Devolve o outro tema."""
    return "escuro" if nome == "claro" else "claro"
