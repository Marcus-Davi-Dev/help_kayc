# -*- coding: utf-8 -*-
"""Funções de apoio dos testes que verificam o que ficou GRAVADO no banco SQLite."""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
import banco


def ler_dados(caminho_json):
    """Abre o banco que fica ao lado do (antigo) caminho do JSON, lê os dados gravados e fecha.
    Usa uma conexão separada da do jogo: só enxerga o que foi confirmado (commit)."""
    b = banco.Banco(banco.caminho_do_banco(caminho_json))
    try:
        return b.carregar_dados()
    finally:
        b.fechar()
