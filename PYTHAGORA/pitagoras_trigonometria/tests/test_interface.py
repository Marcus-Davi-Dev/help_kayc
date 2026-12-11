# -*- coding: utf-8 -*-
"""Testes de fumaça da interface. Usa o pygame real (driver 'dummy') se instalado;
caso contrário usa tests/fake_pygame (que NÃO desenha: só exercita lógica e eventos)."""
import os, sys, tempfile, unittest
from pathlib import Path

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(AQUI))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
try:
    import pygame
except ImportError:
    sys.path.insert(0, os.path.join(AQUI, "fake_pygame"))
    import pygame
USANDO_FAKE = hasattr(pygame, "LOG")                 # atributo exclusivo do simulador
import app_pygame as m
import configuracao


def E(tipo, **k):
    return pygame.event.Event(tipo, **k)


class Base(unittest.TestCase):
    def setUp(self):
        configuracao.LOG.disabled = True
        self.pasta = tempfile.TemporaryDirectory()
        self.caminho = Path(self.pasta.name) / "dados.json"
        self.app = m.App(caminho_dados=self.caminho)
        m._estado_cursor["dt"] = 1 / 60

    def tearDown(self):
        configuracao.LOG.disabled = False
        self.pasta.cleanup()

    def quadro(self, n=3):
        for _ in range(n):
            self.app.desenhar_quadro()

    def clique(self, x, y):
        self.app.tratar_evento(E(pygame.MOUSEBUTTONDOWN, pos=(x, y), button=1))
        self.app.tratar_evento(E(pygame.MOUSEBUTTONUP, pos=(x, y), button=1))

    def digitar(self, texto):
        for ch in texto:
            self.app.tratar_evento(E(pygame.KEYDOWN, key=ord(ch), unicode=ch))

    def tecla(self, k, u=""):
        self.app.tratar_evento(E(pygame.KEYDOWN, key=k, unicode=u))


class TestTelas(Base):
    def test_todas_as_telas_desenham(self):
        for chave in m.TELAS:
            self.app.ir(chave)
            self.quadro()

    def test_fluxo_nome_e_salvamento(self):
        self.assertEqual(self.app.chave, "nome")
        self.digitar("ana")
        self.tecla(pygame.K_RETURN, "\r")
        self.assertEqual((self.app.chave, self.app.nome), ("menu", "Ana"))
        self.assertEqual(configuracao.carregar(self.caminho).nome, "Ana")
        # nova sessão: já começa no menu com o nome salvo
        app2 = m.App(caminho_dados=self.caminho)
        self.assertEqual((app2.chave, app2.nome), ("menu", "Ana"))

    def test_calculadoras(self):
        casos = {"pitagoras": [(0, ["3", "4"], "Hipotenusa a = 5,00"),
                               (1, ["3", "5"], None),
                               (2, ["3", "4", "5"], "SIM! Formam um triângulo retângulo.")],
                 "trigonometria": [(0, ["3", "4,5"], "Ângulo ≈ 33,7°"), (1, ["95", "20"], None)]}
        for chave, lista in casos.items():
            self.app.ir(chave)
            t = self.app.tela_atual
            for modo, valores, esperado in lista:
                t.selecionar(modo)
                for campo, v in zip(t.campos, valores):
                    campo.texto = v
                self.tecla(pygame.K_RETURN, "\r")
                self.quadro()
                if esperado:
                    self.assertEqual(t.res["linhas"][-1][0], esperado)
                else:
                    self.assertTrue(t.erro)
            t.selecionar(0)
            self.tecla(pygame.K_RETURN, "\r")            # campos vazios
            self.assertIn("Preencha", t.erro)

    def test_quiz_completo_salva_historico(self):
        self.app.ir("quiz")
        q = self.app.tela_atual
        q.iniciar(8)
        for _ in range(8):
            resp = str(q.sorteadas[q.i][1]).replace(".", ",")
            self.digitar(resp)
            self.tecla(pygame.K_RETURN, "\r")
            self.tecla(pygame.K_RETURN, "\r")
            self.quadro(1)
        self.assertEqual((q.estado, q.acertos), ("final", 8))
        self.assertEqual(configuracao.carregar(self.caminho).historico, [[8, 8]])

    def test_quiz_duas_tentativas(self):
        self.app.ir("quiz")
        q = self.app.tela_atual
        q.iniciar(1)
        self.digitar("999"); self.tecla(pygame.K_RETURN, "\r")
        self.assertEqual((q.tentativa, q.status), (2, "respondendo"))
        self.digitar("999"); self.tecla(pygame.K_RETURN, "\r")
        self.assertEqual(q.status, "acabou")
        self.assertEqual(q.acertos, 0)

    def test_ternas_toque_e_arrasto(self):
        self.app.ir("ternas")
        t = self.app.tela_atual
        for _ in range(8):                               # +10 até 100
            self.clique(*t.passos[3].rect.center)
        self.assertEqual(t.limite, 100)
        y0 = t.Y_TAB + 5
        self.clique(100, y0 + t.ALT_LIN * 2)             # toque simples seleciona
        self.assertEqual(t.sel, 2)
        self.app.tratar_evento(E(pygame.MOUSEBUTTONDOWN, pos=(100, 400), button=1))
        self.app.tratar_evento(E(pygame.MOUSEMOTION, pos=(100, 300)))     # arrasta p/ cima
        self.app.tratar_evento(E(pygame.MOUSEBUTTONUP, pos=(100, 300), button=1))
        self.assertGreater(t.scroll, 0)
        self.assertEqual(t.sel, 2)                       # arrastar NÃO muda a seleção
        self.quadro()


class TestConfigEPerfis(Base):
    def test_mudar_qualidade_e_persistir(self):
        self.app.ir("configuracao")
        self.app.mudar_config("qualidade", "baixa")
        self.assertFalse(m.PERFIL["sombras"])
        self.assertEqual(m.PERFIL["fundo"], "solido")
        self.quadro()
        self.app.mudar_config("qualidade", "alta")
        self.assertTrue(m.PERFIL["sombras"])
        self.app.mudar_config("fps", 30)
        self.assertEqual(configuracao.carregar(self.caminho).config.fps, 30)

    def test_tela_de_config_por_clique(self):
        self.app.ir("configuracao")
        t = self.app.tela_atual
        self.quadro()
        _, chave, itens, _, botoes, _ = next(g for g in t.grupos if g[1] == "qualidade")
        self.clique(*botoes[0].rect.center)              # "Baixa"
        self.assertEqual(self.app.dados.config.qualidade, "baixa")

    def test_apagar_historico_pede_confirmacao(self):
        self.app.historico.append([3, 5])
        self.app.ir("configuracao")
        t = self.app.tela_atual
        self.clique(*t.btn_apagar.rect.center)
        self.assertEqual(len(self.app.historico), 1)     # 1º toque só pede confirmação
        self.clique(*t.btn_apagar.rect.center)
        self.assertEqual(self.app.historico, [])

    def test_perfil_baixo_sem_animacao(self):
        self.app.mudar_config("qualidade", "baixa")
        m._estado_cursor["animando"] = False
        self.assertEqual(m.animar(0.0, 1.0), 1.0)
        self.assertFalse(m._estado_cursor["animando"])

    def test_animar_usa_dt(self):
        self.app.mudar_config("qualidade", "alta")
        m._estado_cursor["dt"] = 0.016
        a = m.animar(0.0, 1.0)
        m._estado_cursor["dt"] = 0.1
        b = m.animar(0.0, 1.0)
        self.assertTrue(0 < a < b < 1)                   # mais tempo => mais perto do alvo


class TestEntradaToque(Base):
    def abrir_pitagoras(self):
        self.app.dados.config.teclado = "sempre"
        self.app.ir("pitagoras")
        return self.app.tela_atual

    def tecla_virtual(self, rotulo):
        botao = next(b for b in self.app.teclado.botoes if b.texto == rotulo)
        self.clique(*botao.rect.center)

    def test_teclado_na_tela_calcula(self):
        t = self.abrir_pitagoras()
        self.assertTrue(self.app.teclado_visivel())
        self.quadro()
        for r in ("3", "Próx.", "4", "OK"):
            self.tecla_virtual(r)
        self.assertEqual(t.res["linhas"][-1][0], "Hipotenusa a = 5,00")
        self.assertFalse(self.app.teclado_visivel())     # fecha ao calcular

    def test_teclado_apagar_e_virgula(self):
        t = self.abrir_pitagoras()
        for r in ("1", ",", "5", "Apagar"):
            self.tecla_virtual(r)
        self.assertEqual(t.campos[0].texto, "1,")

    def test_clique_no_teclado_nao_atravessa(self):
        t = self.abrir_pitagoras()
        self.clique(500, 600)                            # espaço vazio dentro do teclado
        self.assertTrue(t.campos[0].ativo)               # campo não perdeu o foco

    def test_teclado_nunca_e_auto(self):
        self.app.dados.config.teclado = "nunca"
        self.app.ir("pitagoras")
        self.assertFalse(self.app.teclado_visivel())
        self.app.dados.config.teclado = "auto"
        self.assertFalse(self.app.modo_toque)
        self.app.tratar_evento(E(pygame.FINGERDOWN)) if hasattr(pygame, "FINGERDOWN") else None
        if hasattr(pygame, "FINGERDOWN"):
            self.assertTrue(self.app.modo_toque)         # toque detectado liga o teclado

    def test_quiz_com_teclado_na_tela(self):
        self.app.dados.config.teclado = "sempre"
        self.app.ir("quiz")
        q = self.app.tela_atual
        q.iniciar(1)
        self.assertTrue(self.app.teclado_visivel())
        resp = str(q.sorteadas[0][1]).replace(".", ",")
        for ch in resp:
            self.tecla_virtual(ch)
        self.tecla_virtual("OK")
        self.assertEqual(q.acertos, 1)
        self.assertFalse(self.app.teclado_visivel())     # acabou: teclado some

    def test_nome_usa_teclado_do_sistema_no_toque(self):
        self.app.dados.config.teclado = "sempre"
        self.app.ir("nome")
        self.quadro()
        self.assertTrue(self.app.texto_ativo)            # campo de texto livre => teclado do sistema
        self.assertFalse(self.app.teclado_visivel())     # (não o numérico)
        if hasattr(pygame, "TEXTINPUT"):
            self.app.tratar_evento(E(pygame.TEXTINPUT, text="Zé"))
            self.assertEqual(self.app.tela_atual.campo.texto, "Zé")


class TestCicloDeVida(Base):
    def test_perda_de_foco_salva_e_pausa(self):
        if not hasattr(pygame, "WINDOWFOCUSLOST"):
            self.skipTest("pygame sem WINDOWFOCUSLOST")
        self.app.historico.append([2, 4])
        self.app.tratar_evento(E(pygame.WINDOWFOCUSLOST))
        self.assertFalse(self.app.em_foco)
        self.assertEqual(configuracao.carregar(self.caminho).historico, [[2, 4]])
        self.app.tratar_evento(E(pygame.WINDOWFOCUSGAINED))
        self.assertTrue(self.app.em_foco)

    def test_esc_volta_ao_menu_e_atalho_config(self):
        self.app.ir("menu")
        self.tecla(ord("c"), "c")
        self.assertEqual(self.app.chave, "configuracao")
        self.tecla(pygame.K_ESCAPE)
        self.assertEqual(self.app.chave, "menu")

    def test_botoes_do_cabecalho(self):
        self.app.ir("teoria")
        self.clique(*self.app.btn_config.rect.center)
        self.assertEqual(self.app.chave, "configuracao")
        self.clique(*self.app.btn_menu.rect.center)
        self.assertEqual(self.app.chave, "menu")

    def test_laco_nao_redesenha_quando_parado(self):
        """A tela redesenha durante as animações de entrada (~0,6 s) e depois PARA de desenhar."""
        self.app.ir("menu")
        indices = []
        iteracao = [0]
        original = self.app.desenhar_quadro
        self.app.desenhar_quadro = lambda: (indices.append(iteracao[0]), original())
        lotes = []
        for _ in range(300):
            lotes.append([])
        lotes.append([E(pygame.QUIT)])

        def fornecer():
            iteracao[0] += 1
            return lotes.pop(0)
        pygame.event.get = fornecer
        self.app.executar()
        self.assertGreater(len(indices), 0)
        self.assertLess(max(indices), 120, "continuou desenhando depois da animação de entrada")
        self.assertLess(len(indices), 80)

    def test_laco_com_campo_ativo_redesenha_periodicamente(self):
        self.app.ir("pitagoras")                         # campo ativo => cursor piscando
        chamadas = []
        original = self.app.desenhar_quadro
        self.app.desenhar_quadro = lambda: (chamadas.append(1), original())
        lotes = [[] for _ in range(120)] + [[E(pygame.QUIT)]]
        pygame.event.get = lambda: lotes.pop(0)
        self.app.executar()
        self.assertGreater(len(chamadas), 3)             # pisca (a cada ~250 ms)
        self.assertLess(len(chamadas), 40)

    def test_sair_encerra_e_salva(self):
        self.app.historico.append([1, 1])
        self.app.ir("sair")
        self.assertFalse(self.app.rodando)
        self.assertEqual(configuracao.carregar(self.caminho).historico, [[1, 1]])

    def test_falha_ao_salvar_nao_derruba(self):
        arquivo = Path(self.pasta.name) / "bloqueio"
        arquivo.write_text("x")
        self.app.caminho_dados = arquivo / "dados.json"
        self.app.salvar()                                # registra aviso, não levanta


@unittest.skipUnless(USANDO_FAKE, "verificação de largura de texto usa as métricas do simulador (PIL)")
class TestLayoutTexto(Base):
    def test_nenhum_texto_fora_da_janela(self):
        pygame.LOG.clear()
        self.app.dados.config.teclado = "sempre"
        for chave in m.TELAS:
            self.app.ir(chave)
            self.quadro(2)
        fora = [(t, round(x), w) for (t, x, y, w) in pygame.LOG if x < 0 or x + w > 1000]
        self.assertEqual(fora, [])

    def test_cartoes_do_menu_nao_estouram(self):
        pygame.LOG.clear()
        self.app.ir("menu")
        self.quadro(2)
        largos = [(t, w) for (t, x, y, w) in pygame.LOG
                  if 150 < y < 520 and any(abs(x - (40 + c * 235 + 18)) < 2 for c in range(4)) and w > 179]
        self.assertEqual(largos, [])


if __name__ == "__main__":
    unittest.main()
