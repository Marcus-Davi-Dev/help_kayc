# -*- coding: utf-8 -*-
import pygame

from util_desenho import (
    C, _PALETA, _estado_cursor, animar, caixa, desenhar_icone, escrever,
    escurecer, fonte, lerp_cor,
)


class Botao:
    """[5] Botão com 4 estados (normal, hover, pressionado, desabilitado) e 2 estilos:
      * preenchido (padrão)   -> ação principal / confirmação
      * contorno=True         -> ação secundária (menos destaque)
    'cor' e 'cor_texto' são NOMES de cor do tema (ou RGB) e são resolvidos a cada quadro,
    por isso o botão acompanha a troca de tema na hora. 'icone' opcional: "sol" ou "lua"."""

    def __init__(self, rect: tuple[int, int, int, int] | pygame.Rect, texto: str,
                 cor: str | tuple[int, int, int] = "azul",
                 cor_texto: str | tuple[int, int, int] | None = None,
                 tam=22, ativo=True, contorno=False, icone=None):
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

    def clicou(self, ev: pygame.event.Event):
        return (ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1
                and self.ativo and self.rect.collidepoint(ev.pos))