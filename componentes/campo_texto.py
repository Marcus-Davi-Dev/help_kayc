# -*- coding: utf-8 -*-
import pygame

from util_desenho import _PALETA, _estado_cursor, caixa, escrever, fonte, lerp_cor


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

    def evento(self, ev: pygame.event.Event):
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
            if _estado_cursor["usar_textinput"] and not self.so_numero:  # teclado do sistema (celular)
                texto_limpo = "".join(ch for ch in ev.text if ch.isprintable())
                candidato = (self.texto + texto_limpo)[: self.max_len]
                if candidato != self.texto and self.cabe(candidato):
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
            if lim.collidepoint(pygame.mouse.get_pos()):
                _estado_cursor["mao"] = True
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
    if not campos:
        return
    atual = -1
    for i, c in enumerate(campos):               # [2]
        if c.ativo:
            atual = i
        c.ativo = False
    campos[(atual + passo) % len(campos)].ativo = True