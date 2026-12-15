# -*- coding: utf-8 -*-
"""
Regras de XP e níveis (SEM pygame: testável em qualquer lugar).

Progressão simples e previsível:
  * custo para ir do nível n ao n+1 = 50 + 25·(n − 1)   (50, 75, 100, 125, ...)
  * XP por resposta correta: Fácil 10 · Médio 20 · Difícil 30
  * acertar na 2ª tentativa vale metade
Nada aqui altera fórmulas, respostas ou regras matemáticas: só conta o que o aluno já fez.
"""
from dataclasses import dataclass
from configuracao import Dados

NIVEL_MAXIMO = 99
XP_BASE = {"Fácil": 10, "Médio": 20, "Difícil": 30}
XP_PADRAO = 10

TITULOS = [(1, "Iniciante"), (3, "Aprendiz"), (5, "Explorador"), (8, "Calculista"),
           (12, "Mestre dos Catetos"), (18, "Mestre de Pitágoras")]


def custo_nivel(n: int):
    """XP necessário para sair do nível n e chegar ao n+1."""
    return 50 + 25 * (n - 1)


def xp_para_nivel(n: int):
    """XP total acumulado necessário para ALCANÇAR o nível n (nível 1 = 0 XP)."""
    if n <= 1:
        return 0
    return 50 * (n - 1) + 25 * (n - 1) * (n - 2) // 2


def nivel_do_xp(xp: int):
    n = 1
    while n < NIVEL_MAXIMO and xp >= xp_para_nivel(n + 1):
        n += 1
    return n


@dataclass
class Progresso:
    nivel: int
    xp_no_nivel: int       # XP já acumulado dentro do nível atual
    xp_necessario: int     # XP que o nível atual exige para o próximo (0 no nível máximo)
    fracao: float          # 0..1 para a barra de XP


def progresso(xp: float):
    xp = max(0, int(xp))
    n = nivel_do_xp(xp)
    if n >= NIVEL_MAXIMO:
        return Progresso(n, 0, 0, 1.0)
    dentro = xp - xp_para_nivel(n)
    necessario = custo_nivel(n)
    return Progresso(n, dentro, necessario, dentro / necessario)


def titulo_do_nivel(n: int):
    titulo = TITULOS[0][1]
    for minimo, nome in TITULOS:
        if n >= minimo:
            titulo = nome
    return titulo


def xp_da_resposta(dificuldade: str, tentativa=1):
    """XP de uma resposta CORRETA. Na 2ª tentativa vale metade (mínimo 1)."""
    base = XP_BASE.get(dificuldade, XP_PADRAO)
    return base if tentativa <= 1 else max(1, base // 2)


@dataclass
class Resultado:
    xp_ganho: int
    nivel_antes: int
    nivel_depois: int

    @property
    def subiu(self):
        return self.nivel_depois > self.nivel_antes


# nesse caso, dados seria do tipo Dados, só que ele foi declarado no app_pygame.py e eu não quero
# arriscar um circular import chato aqui
def registrar_resposta(dados: Dados, acertou: bool, dificuldade=None, tentativa=1):
    """Atualiza o perfil com UMA resposta finalizada (chame uma única vez por questão).
    'dados' precisa ter os atributos xp, respondidas e acertos (ver configuracao.Dados)."""
    antes = nivel_do_xp(dados.xp)
    ganho = xp_da_resposta(dificuldade if dificuldade is not None else "Fácil", tentativa) if acertou else 0
    dados.respondidas += 1
    if acertou:
        dados.acertos += 1
    dados.xp += ganho
    return Resultado(ganho, antes, nivel_do_xp(dados.xp))
