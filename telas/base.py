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
