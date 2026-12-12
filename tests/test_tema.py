# -*- coding: utf-8 -*-
"""Tema claro/escuro, identidade Pythagora e geometria dos botões."""
import os, re, sys, tempfile, unittest
from pathlib import Path

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
try:
    import pygame
except ImportError:
    sys.path.insert(0, os.path.join(AQUI, "fake_pygame"))
    import pygame
USANDO_FAKE = hasattr(pygame, "LOG")
import app_pygame as m
import configuracao
import logica
import tema


def E(tipo, **k):
    return pygame.event.Event(tipo, **k)


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


# ====================================================================== paletas (sem interface)
class TestPaletas(unittest.TestCase):
    def test_mesmas_chaves_e_valores_validos(self):
        self.assertEqual(set(tema.PALETAS["claro"]), set(tema.PALETAS["escuro"]))
        for nome in tema.TEMAS:
            for chave, rgb in tema.paleta(nome).items():
                self.assertEqual(len(rgb), 3, chave)
                self.assertTrue(all(isinstance(v, int) and 0 <= v <= 255 for v in rgb), (nome, chave))

    def test_contraste_minimo_nos_dois_temas(self):
        for nome in tema.TEMAS:
            p = tema.paleta(nome)
            for texto, fundo, minimo in tema.PARES_CONTRASTE:
                r = tema.contraste(p[texto], p[fundo])
                self.assertGreaterEqual(r, minimo, f"{nome}: {texto} sobre {fundo} = {r:.2f} (< {minimo})")

    def test_escuro_nao_usa_preto_absoluto_nas_superficies(self):
        p = tema.paleta("escuro")
        for chave in ("fundo_topo", "fundo_base", "bg", "painel", "painel_sutil", "campo", "cab_topo", "cab_base",
                      "rodape_fundo", "teclado", "banner", "tabela_cab"):
            self.assertGreater(sum(p[chave]), 30, chave)          # nada de (0,0,0)

    def test_fundo_claro_e_claro_e_escuro_e_escuro(self):
        self.assertGreater(tema.luminancia(tema.paleta("claro")["bg"]), 0.8)
        self.assertLess(tema.luminancia(tema.paleta("escuro")["bg"]), 0.05)

    def test_identidade_vem_da_imagem_de_referencia(self):
        p = tema.paleta("escuro")
        self.assertEqual(p["bg"], (17, 24, 39))                   # fundo azul-grafite da referência
        self.assertEqual(p["azul"], (96, 165, 250))               # azul do triângulo
        self.assertEqual(p["marcador"], (251, 191, 36))           # âmbar do ângulo reto
        self.assertEqual(p["azul_esc"], (147, 197, 253))          # cor do lema

    def test_alternar_e_nome_invalido(self):
        self.assertEqual(tema.alternar("claro"), "escuro")
        self.assertEqual(tema.alternar("escuro"), "claro")
        self.assertEqual(tema.paleta("xyz"), tema.paleta(tema.TEMA_PADRAO))

    def test_fixos_iguais_nos_dois_temas(self):
        for chave in tema.FIXOS:
            self.assertEqual(tema.paleta("claro")[chave], tema.paleta("escuro")[chave])


class TestTemaPersistencia(unittest.TestCase):
    def setUp(self):
        configuracao.LOG.disabled = True
        self.pasta = tempfile.TemporaryDirectory()
        self.caminho = Path(self.pasta.name) / "dados.json"

    def tearDown(self):
        configuracao.LOG.disabled = False
        self.pasta.cleanup()

    def test_padrao_ida_e_volta_e_invalido(self):
        self.assertEqual(configuracao.carregar(self.caminho).config.tema, "claro")
        d = configuracao.Dados(configuracao.Config(tema="escuro"))
        configuracao.salvar(d, self.caminho)
        self.assertEqual(configuracao.carregar(self.caminho).config.tema, "escuro")
        self.caminho.write_text('{"config": {"tema": "neon"}}', encoding="utf-8")
        self.assertEqual(configuracao.carregar(self.caminho).config.tema, "claro")

    def test_arquivo_antigo_sem_tema_mantem_o_resto(self):
        self.caminho.write_text('{"config": {"qualidade": "baixa", "fps": 30}, "nome": "Ana"}', encoding="utf-8")
        d = configuracao.carregar(self.caminho)
        self.assertEqual((d.config.tema, d.config.qualidade, d.config.fps, d.nome), ("claro", "baixa", 30, "Ana"))


# ====================================================================== interface
class Base(unittest.TestCase):
    def setUp(self):
        configuracao.LOG.disabled = True
        self.pasta = tempfile.TemporaryDirectory()
        self.caminho = Path(self.pasta.name) / "dados.json"
        m._estado_cursor["dt"] = 1 / 60
        pygame.mouse.pos = (0, 0)
        self.relogio = [100.0]                       # relógio das animações, controlado pelo teste
        self._agora = m.agora
        m.agora = lambda: self.relogio[0]
        # registra a cor de TODO texto pedido, mesmo quando o cache de textos evita re-renderizar
        self._renderizar = m.renderizar

        def registrar(conteudo, tam, negrito, cor):
            if USANDO_FAKE:
                pygame._registrar(cor)
            return self._renderizar(conteudo, tam, negrito, cor)
        m.renderizar = registrar
        self.app = m.App(caminho_dados=self.caminho)
        self.assertEqual(m.TEMA_ATIVO, "claro")

    def tearDown(self):
        m.agora = self._agora
        m.renderizar = self._renderizar
        m.aplicar_tema("claro")
        configuracao.LOG.disabled = False
        self.pasta.cleanup()

    def quadro(self, n=3):
        for _ in range(n):
            self.relogio[0] += 1 / 60                # o tempo passa de verdade entre os quadros
            m._estado_cursor["dt"] = 1 / 60
            self.app.desenhar_quadro()

    def clique(self, x, y):
        self.app.tratar_evento(E(pygame.MOUSEBUTTONDOWN, pos=(x, y), button=1))

    def digitar(self, texto):
        for ch in texto:
            self.app.tratar_evento(E(pygame.KEYDOWN, key=ord(ch), unicode=ch))

    def enter(self):
        self.app.tratar_evento(E(pygame.KEYDOWN, key=pygame.K_RETURN, unicode="\r"))


class TestTrocaDeTema(Base):
    def test_botao_do_cabecalho_alterna_na_hora(self):
        self.app.ir("teoria")
        self.quadro()
        tela = self.app.tela_atual
        self.assertEqual((self.app.btn_tema.texto, self.app.btn_tema.icone), ("Claro", "sol"))
        self.clique(*self.app.btn_tema.rect.center)
        self.assertEqual(m.TEMA_ATIVO, "escuro")
        self.assertEqual(m.PAINEL, tema.PALETAS["escuro"]["painel"])
        self.assertEqual(m.TEXTO, tema.PALETAS["escuro"]["texto"])
        self.assertIs(self.app.tela_atual, tela)                       # mesma tela: nada foi reiniciado
        self.quadro()
        self.assertEqual((self.app.btn_tema.texto, self.app.btn_tema.icone), ("Escuro", "lua"))
        self.clique(*self.app.btn_tema.rect.center)
        self.assertEqual((m.TEMA_ATIVO, m.PAINEL), ("claro", tema.PALETAS["claro"]["painel"]))

    def test_botao_de_tema_existe_em_todas_as_telas(self):
        for chave in m.TELAS:
            self.app.ir(chave)
            self.assertIn(self.app.btn_tema, self.app.botoes_cab, chave)

    def test_troca_preserva_o_estado_da_tela(self):
        self.app.ir("pitagoras")
        t = self.app.tela_atual
        t.campos[0].texto, t.campos[1].texto = "3", "4"
        self.enter()
        self.quadro()
        res = t.res
        self.app.alternar_tema()
        self.assertIs(self.app.tela_atual, t)
        self.assertEqual((t.campos[0].texto, t.campos[1].texto), ("3", "4"))
        self.assertIs(t.res, res)
        self.quadro()

    def test_troca_no_meio_do_quiz_nao_perde_feedback(self):
        self.app.ir("quiz")
        q = self.app.tela_atual
        q.iniciar(1)
        q.sorteadas = [logica.BANCO_QUESTOES[0]]
        self.digitar("999"); self.enter()
        self.assertEqual((q.msg_cor, q.tentativa), ("laranja", 2))
        self.app.alternar_tema()
        self.quadro()
        self.assertEqual(q.msg_cor, "laranja")                        # nome da cor, não RGB antigo
        self.digitar("5"); self.enter()
        self.assertEqual((q.msg_cor, q.acertos), ("verde", 1))

    def test_preferencia_salva_e_restaurada(self):
        self.app.alternar_tema()
        self.assertEqual(configuracao.carregar(self.caminho).config.tema, "escuro")
        m.aplicar_tema("claro")                                        # simula novo processo
        app2 = m.App(caminho_dados=self.caminho)
        self.assertEqual(m.TEMA_ATIVO, "escuro")
        self.assertEqual(m.PAINEL, tema.PALETAS["escuro"]["painel"])
        app2.ir("menu")
        app2.desenhar_quadro()

    def test_tela_de_configuracoes_tem_linha_de_tema(self):
        self.app.ir("configuracao")
        t = self.app.tela_atual
        self.assertEqual(t.grupos[0][1], "tema")
        _, chave, itens, _, botoes, _ = t.grupos[0]
        self.assertEqual([b.icone for b in botoes], ["sol", "lua"])
        self.assertEqual([b.texto for b in botoes], ["Claro", "Escuro"])
        self.quadro()
        self.clique(*botoes[1].rect.center)                            # "Escuro"
        self.assertEqual(m.TEMA_ATIVO, "escuro")
        self.assertEqual(self.app.dados.config.tema, "escuro")
        self.quadro()
        self.clique(*botoes[0].rect.center)
        self.assertEqual(m.TEMA_ATIVO, "claro")

    def test_trocar_tema_nao_muda_qualidade_nem_dados(self):
        self.app.dados.xp, self.app.dados.respondidas = 80, 5
        self.app.mudar_config("qualidade", "baixa")
        self.app.alternar_tema()
        d = configuracao.carregar(self.caminho)
        self.assertEqual((d.config.qualidade, d.xp, d.respondidas), ("baixa", 80, 5))

    def test_qualidade_baixa_sem_transicao_mas_com_tema(self):
        self.app.mudar_config("qualidade", "baixa")
        self.app.alternar_tema()
        self.app.ir("menu")
        self.assertEqual(self.app.fade, 0)
        self.quadro()


@unittest.skipUnless(USANDO_FAKE, "auditoria de cores usa o registro do simulador")
class TestAuditoriaDeCores(Base):
    """Depois da troca, NENHUMA cor exclusiva do tema anterior pode aparecer em lugar nenhum."""

    @staticmethod
    def exclusivas(de, para):
        a = {tuple(v) for v in tema.PALETAS[de].values()}
        b = {tuple(v) for v in tema.PALETAS[para].values()} | {tuple(v) for v in tema.FIXOS.values()}
        return a - b

    def cenarios(self):
        def pitagoras():
            self.app.ir("pitagoras"); t = self.app.tela_atual
            t.campos[0].texto, t.campos[1].texto = "3", "4"; self.enter()

        def pitagoras_erro():
            self.app.ir("pitagoras"); self.enter()

        def trig_modo_ang():
            self.app.ir("trigonometria"); t = self.app.tela_atual; t.selecionar(1)
            t.campos[0].texto, t.campos[1].texto = "30", "20"; self.enter()

        def quiz_config():
            self.app.ir("quiz")

        def quiz_dica():
            self.app.ir("quiz"); q = self.app.tela_atual; q.iniciar(2); q.sorteadas = list(logica.BANCO_QUESTOES[:2])
            self.digitar("999"); self.enter()

        def quiz_acerto():
            self.app.ir("quiz"); q = self.app.tela_atual; q.iniciar(2); q.sorteadas = list(logica.BANCO_QUESTOES[:2])
            self.digitar("5"); self.enter()

        def quiz_erro_final():
            self.app.ir("quiz"); q = self.app.tela_atual; q.iniciar(2); q.sorteadas = list(logica.BANCO_QUESTOES[:2])
            self.digitar("999"); self.enter(); self.digitar("999"); self.enter()

        def quiz_final():
            self.app.ir("quiz"); q = self.app.tela_atual; q.iniciar(1); q.sorteadas = [logica.BANCO_QUESTOES[0]]
            self.digitar("5"); self.enter(); self.enter()

        def perfil_aviso():
            self.app.ir("perfil"); t = self.app.tela_atual; t.campo.texto = ""; self.enter(); t.salvar_nome()

        def menu_banner():
            self.app.ir("menu"); self.app.mostrar_nivel(4)

        def teclado():
            self.app.dados.config.teclado = "sempre"; self.app.ir("pitagoras")

        def historico():
            self.app.historico.extend([[5, 5], [3, 5], [1, 5]]); self.app.ir("historico")

        def ternas():
            self.app.ir("ternas"); self.app.tela_atual.sel = 2

        simples = [lambda c=c: self.app.ir(c) for c in m.TELAS]
        return simples + [pitagoras, pitagoras_erro, trig_modo_ang, quiz_config, quiz_dica, quiz_acerto,
                          quiz_erro_final, quiz_final, perfil_aviso, menu_banner, teclado, historico, ternas]

    def percorrer(self, de, para):
        proibidas = self.exclusivas(de, para)
        self.assertGreater(len(proibidas), 20)                                  # a checagem tem dentes
        for montar in self.cenarios():
            m.aplicar_tema("claro"); self.app.dados.config.tema = "claro"
            self.app = m.App(caminho_dados=Path(self.pasta.name) / f"x{id(montar)}.json")
            if de == "escuro":
                self.app.mudar_config("tema", "escuro")
            self.app.dados.nome = "Ana"
            montar()
            self.quadro(25)                                                     # animações já em andamento/terminadas
            pygame.CORES.clear()
            self.app.mudar_config("tema", para)                                 # troca com a tela JÁ montada
            self.quadro(40)
            usadas = pygame.CORES & proibidas
            self.assertEqual(usadas, set(), f"{de}->{para}: cores do tema antigo ainda em uso: {sorted(usadas)}")

    def test_claro_para_escuro(self):
        self.percorrer("claro", "escuro")

    def test_escuro_para_claro(self):
        self.percorrer("escuro", "claro")

    def test_cada_tema_usa_a_propria_identidade(self):
        for nome in tema.TEMAS:
            self.app.mudar_config("tema", nome)
            pygame.CORES.clear()
            for chave in ("nome", "menu", "perfil"):
                self.app.ir(chave); self.quadro(3)
            p = tema.paleta(nome)
            for token in ("painel", "texto", "azul", "marcador"):
                self.assertIn(p[token], pygame.CORES, f"{nome}: {token}")


class TestSemCoresFixas(unittest.TestCase):
    def test_codigo_nao_tem_cores_rgb_espalhadas(self):
        """Toda cor vem de tema.py: nenhum literal (r, g, b) no app_pygame.py (exceto coordenadas)."""
        fonte = ler(os.path.join(RAIZ, "app_pygame.py")).splitlines()
        padrao = re.compile(r"\(\s*\d{1,3},\s*\d{1,3},\s*\d{1,3}(?:,\s*\d{1,3})?\s*\)")
        ignorar = ("Rect(", "margens", "Botao(", "CampoTexto(", "enumerate(", "grupo_centralizado(",
                   "Curiosidade", "(3, 4, 5)", "zip(")
        suspeitas = [(i, l.strip()) for i, l in enumerate(fonte, 1)
                     if padrao.search(l) and not any(t in l for t in ignorar)]
        self.assertEqual(suspeitas, [])

    def test_modulos_nao_usam_nomes_antigos_de_cor(self):
        s = ler(os.path.join(RAIZ, "app_pygame.py"))
        for velho in (r"\bNAVY\b", r"\bCLARO\b", r"\bBRANCO\b", r"\bCOR_XP\b"):
            self.assertIsNone(re.search(velho, s), velho)


class TestEstadosDoBotao(Base):
    def setUp(self):
        super().setUp()
        self.textos = []
        self._escrever = m.escrever
        m.escrever = lambda tela, conteudo, tam, cor, pos, *a, **k: (self.textos.append((conteudo, cor, pos)),
                                                                     self._escrever(tela, conteudo, tam, cor, pos, *a, **k))[1]

    def tearDown(self):
        m.escrever = self._escrever
        pygame.mouse.pos = (0, 0)
        pygame.mouse.get_pressed = staticmethod(lambda: (False, False, False))
        super().tearDown()

    def desenhar(self, botao):
        self.textos.clear()
        botao.desenhar(self.app.janela)
        return next(t for t in self.textos if t[0] == botao.texto)

    def test_normal_hover_pressionado_e_desabilitado(self):
        b = m.Botao((100, 100, 200, 48), "OK", "azul")
        _, cor, pos = self.desenhar(b)
        self.assertEqual((cor, pos), (m.SOBRE_COR, (200, 124)))              # normal: texto legível sobre o azul
        pygame.mouse.pos = (150, 120)
        for _ in range(30):
            self.desenhar(b)
        self.assertGreater(b.hover, 0.95)                                    # hover chega ao fim
        _, _, pos = self.desenhar(b)
        self.assertLess(pos[1], 124)                                         # "sobe" no hover
        pygame.mouse.get_pressed = staticmethod(lambda: (True, False, False))
        _, _, pos = self.desenhar(b)
        self.assertEqual(pos[1], 127)                                        # pressionado: afunda 3 px
        pygame.mouse.get_pressed = staticmethod(lambda: (False, False, False))
        pygame.mouse.pos = (0, 0)
        d = m.Botao((100, 100, 200, 48), "OK", "azul", ativo=False)
        _, cor, _ = self.desenhar(d)
        self.assertEqual(cor, m.TEXTO_DESAB)                                 # desabilitado: cor própria
        self.assertFalse(d.clicou(E(pygame.MOUSEBUTTONDOWN, pos=(150, 120), button=1)))

    def test_secundario_usa_contorno_e_texto_neutro(self):
        b = m.Botao((100, 100, 200, 48), "Voltar", "cinza", contorno=True)
        self.assertEqual(self.desenhar(b)[1], m.TEXTO)
        p = m.Botao((100, 100, 200, 48), "Apagar", "vermelho", contorno=True)
        self.assertEqual(self.desenhar(p)[1], m.VERMELHO)

    def test_cor_do_botao_acompanha_o_tema(self):
        b = m.Botao((100, 100, 200, 48), "OK", "azul")
        antes = self.desenhar(b)[1]
        self.app.alternar_tema()
        depois = self.desenhar(b)[1]
        self.assertNotEqual(antes, depois)                                   # branco no claro, grafite no escuro
        self.assertEqual(depois, tema.PALETAS["escuro"]["sobre_cor"])


# ====================================================================== geometria dos botões
def widgets(tela):
    achados = []

    def visitar(obj, nivel=0):
        if isinstance(obj, (m.Botao, m.CampoTexto)):
            achados.append(obj)
        elif nivel < 4 and isinstance(obj, (list, tuple)):
            for x in obj:
                visitar(x, nivel + 1)
        elif nivel < 4 and isinstance(obj, dict):
            for x in obj.values():
                visitar(x, nivel + 1)
    for chave, valor in vars(tela).items():
        if chave != "app":
            visitar(valor)
    return achados


def cruzam(a, b):
    return not (a.right <= b.x or b.right <= a.x or a.bottom <= b.y or b.bottom <= a.y)


class TestGeometria(Base):
    AREA = (0, m.TOPO, m.LARGURA_JANELA, m.ALTURA_JANELA - m.RODAPE)      # x0, y0, x1, y1

    def estados(self):
        """(descrição, função que monta o estado) para cada tela/estado com controles."""
        app = self.app
        itens = [(c, (lambda c=c: app.ir(c))) for c in m.TELAS]

        def quiz(estado):
            def montar():
                app.ir("quiz"); q = app.tela_atual
                if estado != "config":
                    q.iniciar(1); q.sorteadas = [logica.BANCO_QUESTOES[0]]
                    if estado == "final":
                        self.digitar("5"); self.enter(); self.enter()
                return None
            return montar
        itens += [("quiz:config", quiz("config")), ("quiz:pergunta", quiz("pergunta")), ("quiz:final", quiz("final"))]

        def calc(chave, modo):
            def montar():
                app.ir(chave); app.tela_atual.selecionar(modo)
            return montar
        itens += [(f"{c}:{k}", calc(c, k)) for c, n in (("pitagoras", 3), ("trigonometria", 2)) for k in range(n)]
        itens.append(("historico:vazio", lambda: app.ir("historico")))
        return itens

    def visiveis(self, nome):
        t = self.app.tela_atual
        todos = widgets(t)
        if nome.startswith("quiz"):
            estado = t.estado
            if estado == "config":
                return list(t.btn_qtd)
            if estado == "pergunta":
                return [t.campo, t.btn_acao]
            return [t.btn_novo, t.btn_hist, t.btn_menu]
        if nome.startswith("historico"):
            return [t.btn_quiz] if not self.app.historico else []
        return todos

    def test_todos_os_controles_dentro_da_area_util(self):
        x0, y0, x1, y1 = self.AREA
        for nome, montar in self.estados():
            montar()
            self.quadro(2)
            for w in self.visiveis(nome):
                r = w.rect
                self.assertTrue(r.x >= x0 and r.y >= y0 and r.right <= x1 and r.bottom <= y1,
                                f"{nome}: {getattr(w, 'texto', getattr(w, 'rotulo', ''))} fora da área útil {r.x, r.y, r.w, r.h}")

    def test_sem_sobreposicao_nem_encostando(self):
        for nome, montar in self.estados():
            montar()
            self.quadro(2)
            ws = self.visiveis(nome)
            for i, a in enumerate(ws):
                for b in ws[i + 1:]:
                    self.assertFalse(cruzam(a.rect, b.rect), f"{nome}: {getattr(a, 'texto', a.rotulo if hasattr(a, 'rotulo') else '')} x {getattr(b, 'texto', '')}")

    def test_areas_de_clique_confortaveis(self):
        for nome, montar in self.estados():
            montar()
            for w in self.visiveis(nome):
                if isinstance(w, m.Botao):
                    self.assertGreaterEqual(w.rect.h, 44, f"{nome}: {w.texto}")
                    self.assertGreaterEqual(w.rect.w, 56, f"{nome}: {w.texto}")

    def test_grupo_centralizado_geometria(self):
        rs = m.grupo_centralizado([190, 190, 190], 540)
        self.assertEqual(rs[0].x - 0, m.LARGURA_JANELA - rs[-1].right)      # margens iguais
        folgas = {rs[i + 1].x - rs[i].right for i in range(2)}
        self.assertEqual(folgas, {m.ESPACO_BOTOES})                          # espaçamento uniforme
        self.assertTrue(all(r.h == m.ALT_BOTAO and r.y == 540 for r in rs))
        um = m.grupo_centralizado([240], 10)[0]
        self.assertEqual(um.x + um.w / 2, m.LARGURA_JANELA / 2)
        coluna = m.grupo_centralizado([200, 140], 0, x0=40, area=440)
        self.assertEqual(coluna[0].x - 40, 480 - coluna[-1].right)

    def centro(self, rects):
        return (min(r.x for r in rects) + max(r.right for r in rects)) / 2

    def test_grupos_de_botoes_estao_centralizados(self):
        casos = []
        self.app.ir("nome"); t = self.app.tela_atual
        casos.append(("nome", [t.campo.rect], 500)); casos.append(("nome:botão", [t.botao.rect], 500))
        self.app.ir("teoria"); t = self.app.tela_atual
        casos.append(("teoria", [t.btn_ant.rect, t.btn_prox.rect], 500))
        for chave in ("pitagoras", "trigonometria"):
            self.app.ir(chave); t = self.app.tela_atual
            casos.append((chave, [t.btn_calc.rect, t.btn_limpar.rect], 260))          # centro da coluna 40..480
        self.app.ir("ternas"); t = self.app.tela_atual
        casos.append(("ternas", [b.rect for b in t.passos] + [t.rect_valor], 270))    # centro da coluna 40..500
        self.app.ir("quiz"); t = self.app.tela_atual
        casos.append(("quiz:resposta", [t.campo.rect, t.btn_acao.rect], 500))
        casos.append(("quiz:final", [t.btn_novo.rect, t.btn_hist.rect, t.btn_menu.rect], 500))
        casos.append(("quiz:quantidade", [b.rect for b in t.btn_qtd], 500))
        self.app.ir("configuracao"); t = self.app.tela_atual
        casos.append(("config:rodapé", [t.btn_nome.rect, t.btn_apagar.rect], 500))
        self.app.ir("historico"); t = self.app.tela_atual
        casos.append(("historico", [t.btn_quiz.rect], 500))
        for nome, rects, esperado in casos:
            self.assertAlmostEqual(self.centro(rects), esperado, delta=1.0, msg=nome)

    def test_espacamento_uniforme_dentro_de_cada_grupo(self):
        def folgas(rects):
            rects = sorted(rects, key=lambda r: r.x)
            return {rects[i + 1].x - rects[i].right for i in range(len(rects) - 1)}
        self.app.ir("quiz"); t = self.app.tela_atual
        self.assertEqual(folgas([t.btn_novo.rect, t.btn_hist.rect, t.btn_menu.rect]), {16})
        self.assertEqual(folgas([t.campo.rect, t.btn_acao.rect]), {16})
        self.app.ir("configuracao"); t = self.app.tela_atual
        self.assertEqual(folgas([t.btn_nome.rect, t.btn_apagar.rect]), {24})
        for _, _, _, _, botoes, _ in t.grupos:
            self.assertEqual(len(folgas([b.rect for b in botoes])), 1)         # mesma folga entre todos
        self.app.ir("ternas"); t = self.app.tela_atual
        self.assertEqual(len(folgas([b.rect for b in t.passos] + [t.rect_valor])), 1)

    def test_botao_principal_e_secundarios_na_hierarquia(self):
        """Em cada grupo, a ação principal é preenchida e as secundárias são de contorno."""
        self.app.ir("quiz"); q = self.app.tela_atual
        self.assertFalse(q.btn_novo.contorno)
        self.assertTrue(q.btn_hist.contorno and q.btn_menu.contorno)
        self.app.ir("pitagoras"); c = self.app.tela_atual
        self.assertFalse(c.btn_calc.contorno)
        self.assertTrue(c.btn_limpar.contorno)
        self.app.ir("teoria"); t = self.app.tela_atual
        self.assertFalse(t.btn_prox.contorno)
        self.assertTrue(t.btn_ant.contorno)
        self.app.ir("configuracao"); cfg = self.app.tela_atual
        self.assertTrue(cfg.btn_apagar.contorno and cfg.btn_nome.contorno)
        self.assertEqual(cfg.btn_apagar.cor, "vermelho")                      # ação destrutiva sinalizada

    def test_teclado_na_tela_dentro_da_janela_e_centralizado(self):
        k = self.app.teclado
        self.assertLessEqual(k.rect.bottom, m.ALTURA_JANELA - m.RODAPE)
        xs = [b.rect.x for b in k.botoes]; fins = [b.rect.right for b in k.botoes]
        self.assertEqual(min(xs), m.LARGURA_JANELA - max(fins))
        for b in k.botoes:
            self.assertTrue(k.rect.x <= b.rect.x and b.rect.right <= k.rect.right and
                            k.rect.y <= b.rect.y and b.rect.bottom <= k.rect.bottom)
        for i, a in enumerate(k.botoes):
            for b in k.botoes[i + 1:]:
                self.assertFalse(cruzam(a.rect, b.rect))

    def test_cartoes_do_menu_alinhados_e_dentro(self):
        self.app.ir("menu")
        cartoes = [r for r, _ in self.app.tela_atual.cartoes]
        self.assertEqual(min(r.x for r in cartoes), m.LARGURA_JANELA - max(r.right for r in cartoes))
        for i, a in enumerate(cartoes):
            self.assertLessEqual(a.bottom, 550)
            for b in cartoes[i + 1:]:
                self.assertFalse(cruzam(a, b))
        perfil = self.app.tela_atual.cartao_perfil
        self.assertLessEqual(perfil.right, m.LARGURA_JANELA - 40)
        self.assertLessEqual(perfil.bottom, m.ALTURA_JANELA - m.RODAPE)

    def test_posicao_logica_dos_controles_e_estavel(self):
        """A janela usa SCALED (coordenadas lógicas fixas 1000x730, ampliadas/reduzidas com barras):
        desenhar, trocar de tema ou ficar parado nunca desloca um controle."""
        self.assertEqual((m.LARGURA_JANELA, m.ALTURA_JANELA), (1000, 730))
        for nome, montar in self.estados():
            montar()
            self.quadro(1)
            antes = [(w.rect.x, w.rect.y, w.rect.w, w.rect.h) for w in self.visiveis(nome)]
            self.quadro(8)
            self.app.alternar_tema()
            self.quadro(8)
            self.app.alternar_tema()
            depois = [(w.rect.x, w.rect.y, w.rect.w, w.rect.h) for w in self.visiveis(nome)]
            self.assertEqual(antes, depois, nome)


class TestCabecalho(Base):
    def test_sem_colisoes_em_todas_as_telas_e_nomes_longos(self):
        for nome in ("Ana", "W" * 20, "Maria Clara da Silva"):
            self.app.nome = nome
            self.app.dados.xp = 12345
            for chave in m.TELAS:
                self.app.ir(chave)
                self.quadro(2)
                bs = [b.rect for b in self.app.botoes_cab]
                for i, a in enumerate(bs):
                    self.assertTrue(a.x >= 0 and a.right <= m.LARGURA_JANELA and a.y >= 0 and a.bottom <= m.TOPO,
                                    (chave, "botão fora do cabeçalho"))
                    for b in bs[i + 1:]:
                        self.assertFalse(cruzam(a, b), (chave, nome))
                chip = self.app.rect_chip
                if chave == "nome":
                    self.assertIsNone(chip)
                    continue
                self.assertFalse(any(cruzam(chip, b) for b in bs), (chave, nome, "etiqueta x botões"))
                self.assertGreaterEqual(chip.x, 300, (chave, nome, "etiqueta largou muito espaço ao título"))

    @unittest.skipUnless(USANDO_FAKE, "mede larguras com o simulador")
    def test_titulo_nao_invade_a_etiqueta(self):
        for nome in ("Ana", "W" * 20):
            self.app.nome = nome
            for chave in m.TELAS:
                self.app.ir(chave)
                pygame.LOG.clear()
                self.quadro(2)
                titulo = m.TITULOS_ESPECIAIS.get(chave, self.app.tela_atual.titulo)
                achados = [(x, w) for (t, x, y, w) in pygame.LOG if t == titulo and 15 < y < 56 and 60 < x < 100]
                self.assertTrue(achados, (chave, titulo))
                x, w = achados[0]
                limite = self.app.rect_chip.x if self.app.rect_chip else self.app.borda_chip
                self.assertLessEqual(x + w, limite - 8, (chave, nome, titulo))


class TestIdentidadePythagora(Base):
    def test_titulo_da_janela(self):
        if USANDO_FAKE:
            self.assertEqual(pygame.display.titulo, "Pythagora")

    def test_nome_aparece_no_cabecalho_e_no_menu(self):
        self.app.ir("menu")
        self.assertEqual(m.TITULOS_ESPECIAIS["menu"], "Pythagora")
        self.assertEqual(m.LEGENDA_CABECALHO["menu"], "MENU PRINCIPAL")
        self.app.ir("teoria")
        self.assertNotIn("teoria", m.LEGENDA_CABECALHO)                       # demais telas: legenda "PYTHAGORA"

    @unittest.skipUnless(USANDO_FAKE, "lê os textos desenhados pelo simulador")
    def test_textos_desenhados_com_o_nome_correto(self):
        self.app.ir("menu")
        pygame.LOG.clear(); self.quadro(3)
        textos = {t for (t, *_r) in pygame.LOG}
        self.assertIn("Pythagora", textos)                                    # título do menu
        self.assertIn("MENU PRINCIPAL", textos)
        self.app.ir("teoria")
        pygame.LOG.clear(); self.quadro(3)
        self.assertIn("PYTHAGORA", {t for (t, *_r) in pygame.LOG})            # legenda do cabeçalho
        self.app.ir("configuracao")
        pygame.LOG.clear(); self.quadro(3)
        self.assertTrue(any("Pythagora" in t for (t, *_r) in pygame.LOG))     # linha de créditos

    def test_tela_inicial_com_logotipo_nome_e_lema(self):
        chamadas = {"logo": 0, "espacado": [], "textos": []}
        original_logo, original_esp, original_esc = m.desenhar_logo, m.escrever_espacado, m.escrever
        m.desenhar_logo = lambda *a, **k: (chamadas.__setitem__("logo", chamadas["logo"] + 1), original_logo(*a, **k))[1]
        m.escrever_espacado = lambda tela, texto, *a, **k: (chamadas["espacado"].append(texto), original_esp(tela, texto, *a, **k))[1]
        m.escrever = lambda tela, texto, *a, **k: (chamadas["textos"].append(texto), original_esc(tela, texto, *a, **k))[1]
        try:
            self.app.ir("nome")
            self.quadro(2)
        finally:
            m.desenhar_logo, m.escrever_espacado, m.escrever = original_logo, original_esp, original_esc
        self.assertGreaterEqual(chamadas["logo"], 1)
        self.assertIn("PYTHAGORA", chamadas["espacado"])
        self.assertIn("MATEMÁTICA · LÓGICA · DESAFIOS", chamadas["espacado"])
        self.assertIn("Aprenda. Resolva. Evolua.", chamadas["textos"])

    def test_logotipo_desenha_nos_dois_temas_e_no_cabecalho_fixo(self):
        for nome in tema.TEMAS:
            self.app.mudar_config("tema", nome)
            m.desenhar_logo(self.app.janela, 500, 100, 1.7)
            m.desenhar_logo(self.app.janela, 38, 14, 0.5, fixo=True, formula=False)

    def test_grafia_do_nome_em_todo_o_codigo(self):
        for arquivo in ("app_pygame.py", "tema.py", "main.py", "pitagoras_trigonometria_pygame.pyw", "buildozer.spec", "README.md"):
            caminho = os.path.join(RAIZ, arquivo)
            if not os.path.exists(caminho):
                continue
            texto = ler(caminho)
            for achado in re.findall(r"(?i)pythagora\w*", texto):
                self.assertIn(achado, ("Pythagora", "PYTHAGORA", "pythagora"), f"{arquivo}: grafia {achado!r}")
        s = ler(os.path.join(RAIZ, "app_pygame.py"))
        self.assertNotIn("Pitágoras & Trigonometria", s)
        self.assertNotIn("PITÁGORAS & TRIGONOMETRIA", s)

    def test_nomes_das_telas_no_cabecalho_coincidem_com_o_menu(self):
        """Padronização: o título de cada tela é o mesmo nome do cartão do menu."""
        nomes_menu = {i[3]: i[1] for i in m.ITENS_MENU}
        for chave in ("teoria", "pitagoras", "trigonometria", "tabela", "ternas", "historico"):
            self.assertEqual(m.TELAS[chave].titulo, nomes_menu[chave], chave)
        self.assertEqual(m.TELAS["quiz"].titulo, nomes_menu["quiz"])


if __name__ == "__main__":
    unittest.main()
