# -*- coding: utf-8 -*-
from __future__ import annotations

from typing import TYPE_CHECKING
import pygame

if TYPE_CHECKING:
    from main import App


class Tela:
    """[5] Classe base: toda tela sabe tratar eventos e se desenhar."""
    titulo = ""

    def __init__(self, app: App):
        self.app = app

    def evento(self, ev: pygame.event.Event):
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