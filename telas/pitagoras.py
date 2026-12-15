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
from telas.calculadora import TelaCalculadora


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


