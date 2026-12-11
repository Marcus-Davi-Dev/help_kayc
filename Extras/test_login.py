# -*- coding: utf-8 -*-
"""Login: cada caractere digitado aparece UMA vez (correção do bug das letras duplicadas).

O Pygame 2 envia, para cada tecla de texto, DOIS eventos: KEYDOWN (com .unicode) e TEXTINPUT (com .text).
O código antigo acrescentava o caractere nos dois ramos. Estes testes usam esse fluxo real."""
import os, sys, tempfile, unittest
from pathlib import Path

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
try:
    import pygame
except ImportError:
    sys.path.insert(0, os.path.join(AQUI, "fake_pygame"))
    import pygame
import app_pygame as m
import configuracao

E = pygame.event.Event
TEM_TEXTINPUT = hasattr(pygame, "TEXTINPUT")


class Base(unittest.TestCase):
    def setUp(self):
        configuracao.LOG.disabled = True
        self.pasta = tempfile.TemporaryDirectory()
        self.app = m.App(caminho_dados=Path(self.pasta.name) / "dados.json")
        self.app.ir("nome")
        self.campo = self.app.tela_atual.campo
        self.campo.texto = ""

    def tearDown(self):
        self.app.banco.fechar()
        m.TEXTINPUT_DISPONIVEL = TEM_TEXTINPUT
        configuracao.LOG.disabled = False
        self.pasta.cleanup()

    def tecla_de_texto(self, ch):
        """O que o Pygame 2 gera ao apertar uma tecla que produz texto."""
        self.app.tratar_evento(E(pygame.KEYDOWN, key=ord(ch.lower()) if ch.isascii() else 0, unicode=ch))
        self.app.tratar_evento(E(pygame.TEXTINPUT, text=ch))

    def digitar(self, texto):
        for ch in texto:
            self.tecla_de_texto(ch)

    def especial(self, tecla, unicode=""):
        self.app.tratar_evento(E(pygame.KEYDOWN, key=tecla, unicode=unicode))


@unittest.skipUnless(TEM_TEXTINPUT, "este ambiente de teste não tem pygame.TEXTINPUT")
class TestSemDuplicacao(Base):
    def test_nomes_variados_aparecem_uma_vez(self):
        for nome in ("Ana", "Ana Maria", "João", "Zé", "Conceição", "A1b2", "O'Neil", "Jean-Luc", "Éder", "x"):
            self.campo.texto = ""
            self.digitar(nome)
            self.assertEqual(self.campo.texto, nome, nome)

    def test_o_caso_do_relato_nao_duplica(self):
        self.digitar("Ana Maria")
        self.assertEqual(self.campo.texto, "Ana Maria")          # antes: "AAnnaa  MMaarriiaa"

    def test_digitacao_rapida_com_eventos_agrupados(self):
        """Várias teclas na fila antes de o programa ler: KEYDOWN, KEYDOWN, TEXTINPUT, TEXTINPUT."""
        for ch in "ab":
            self.app.tratar_evento(E(pygame.KEYDOWN, key=ord(ch), unicode=ch))
        for ch in "ab":
            self.app.tratar_evento(E(pygame.TEXTINPUT, text=ch))
        self.assertEqual(self.campo.texto, "ab")

    def test_texto_composto_ou_colado_de_uma_vez(self):
        self.app.tratar_evento(E(pygame.TEXTINPUT, text="ação"))
        self.assertEqual(self.campo.texto, "ação")

    def test_accent_morto_envia_so_o_caractere_final(self):
        # tecla morta (´) + e: o KEYDOWN traz "é" e o TEXTINPUT também traz "é"
        self.tecla_de_texto("é")
        self.assertEqual(self.campo.texto, "é")

    def test_backspace_apaga_um_por_vez_e_nao_duplica(self):
        self.digitar("Mariana")
        self.especial(pygame.K_BACKSPACE, "\x08")
        self.assertEqual(self.campo.texto, "Marian")
        self.especial(pygame.K_BACKSPACE, "\x08")
        self.especial(pygame.K_BACKSPACE, "\x08")
        self.assertEqual(self.campo.texto, "Mari")
        for _ in range(10):                                       # apagar além do começo não quebra
            self.especial(pygame.K_BACKSPACE, "\x08")
        self.assertEqual(self.campo.texto, "")
        self.digitar("Bia")                                       # e dá para voltar a digitar
        self.assertEqual(self.campo.texto, "Bia")

    def test_teclas_especiais_nao_viram_texto(self):
        self.digitar("Ana")
        for tecla, u in ((pygame.K_TAB, "\t"), (pygame.K_LEFT, ""), (pygame.K_ESCAPE, "\x1b")):
            self.app.tratar_evento(E(pygame.KEYDOWN, key=tecla, unicode=u))
        self.assertEqual(self.campo.texto, "Ana")

    def test_espacos_sao_aceitos_e_o_nome_final_e_limpo(self):
        self.digitar("  ana maria  ")
        self.assertEqual(self.campo.texto, "  ana maria  ")
        self.especial(pygame.K_RETURN, "\r")                      # Enter confirma
        self.assertEqual(self.app.chave, "menu")
        self.assertEqual(self.app.nome, "Ana Maria")              # strip + title

    def test_enter_confirma_e_vazio_vira_estudante(self):
        self.especial(pygame.K_RETURN, "\r")
        self.assertEqual((self.app.chave, self.app.nome), ("menu", "Estudante"))

    def test_nome_longo_respeita_limite_e_largura(self):
        self.digitar("A" * 40)
        self.assertLessEqual(len(self.campo.texto), self.campo.max_len)
        self.assertTrue(self.campo.cabe(self.campo.texto))
        self.assertEqual(set(self.campo.texto), {"A"})            # sem caracteres repetidos extras
        self.campo.texto = ""
        self.digitar("W" * 40)                                    # letras largas: para pela largura
        self.assertTrue(self.campo.cabe(self.campo.texto))

    def test_campo_inativo_nao_recebe_texto(self):
        self.campo.ativo = False
        self.digitar("abc")
        self.assertEqual(self.campo.texto, "")

    def test_cursor_e_texto_estavel_entre_quadros(self):
        self.digitar("Leo")
        for _ in range(30):
            self.app.desenhar_quadro()
        self.assertEqual(self.campo.texto, "Leo")                 # redesenhar não altera o texto

    def test_caractere_de_controle_e_ignorado(self):
        self.app.tratar_evento(E(pygame.TEXTINPUT, text="a\x00b\n"))
        self.assertEqual(self.campo.texto, "ab")

    def test_campos_numericos_via_teclado_real(self):
        self.app.ir("pitagoras")
        c = self.app.tela_atual.campos[0]
        self.digitar("3,5")
        self.assertEqual(c.texto, "3,5")
        self.digitar("abc")                                       # letras não entram em campo numérico
        self.assertEqual(c.texto, "3,5")

    def test_perfil_nome_sem_duplicar(self):
        self.app.ir("perfil")
        campo = self.app.tela_atual.campo
        campo.texto, campo.ativo = "", True
        self.digitar("Kayc")
        self.assertEqual(campo.texto, "Kayc")

    def test_teclado_na_tela_continua_funcionando(self):
        self.app.dados.config.teclado = "sempre"
        self.app.ir("pitagoras")
        botao = next(b for b in self.app.teclado.botoes if b.texto == "7")
        self.app.tratar_evento(E(pygame.MOUSEBUTTONDOWN, pos=botao.rect.center, button=1))
        self.assertEqual(self.app.tela_atual.campos[0].texto, "7")   # evento sintético: 1 caractere


class TestSemTextInput(Base):
    def test_pygame_antigo_usa_so_o_keydown(self):
        """Sem pygame.TEXTINPUT (Pygame 1.x) o KEYDOWN é a única fonte do caractere."""
        m.TEXTINPUT_DISPONIVEL = False
        for ch in "Ana":
            self.app.tratar_evento(E(pygame.KEYDOWN, key=ord(ch.lower()), unicode=ch))
        self.assertEqual(self.campo.texto, "Ana")


if __name__ == "__main__":
    unittest.main()
