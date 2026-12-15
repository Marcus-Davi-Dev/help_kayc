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
