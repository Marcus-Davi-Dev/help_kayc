# -*- coding: utf-8 -*-
"""Integração: perfil, XP/níveis no quiz, salvamento adiado e animações (sem alterar a matemática)."""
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
import logica
import progresso


def E(tipo, **k):
    return pygame.event.Event(tipo, **k)


class Base(unittest.TestCase):
    def setUp(self):
        configuracao.LOG.disabled = True
        self.pasta = tempfile.TemporaryDirectory()
        self.caminho = Path(self.pasta.name) / "dados.json"
        self.relogio = [100.0]                           # relógio controlável das animações
        self._agora = m.agora
        m.agora = lambda: self.relogio[0]
        m._estado_cursor["dt"] = 1 / 60
        self.app = m.App(caminho_dados=self.caminho)
        self.app.mudar_config("qualidade", "alta")
        self.escritas = 0
        self._salvar = configuracao.salvar

        def contar(dados, caminho):
            self.escritas += 1
            return self._salvar(dados, caminho)
        configuracao.salvar = contar

    def tearDown(self):
        configuracao.salvar = self._salvar
        m.agora = self._agora
        configuracao.LOG.disabled = False
        self.pasta.cleanup()

    def avancar(self, segundos, passo=1 / 60):
        """Avança o relógio desenhando quadros (como o laço faria)."""
        t = 0.0
        while t < segundos:
            self.relogio[0] += passo
            m._estado_cursor["dt"] = passo
            self.app.desenhar_quadro()
            t += passo

    def digitar(self, texto):
        for ch in texto:
            self.app.tratar_evento(E(pygame.KEYDOWN, key=ord(ch), unicode=ch))

    def enter(self):
        self.app.tratar_evento(E(pygame.KEYDOWN, key=pygame.K_RETURN, unicode="\r"))

    def clique(self, x, y):
        self.app.tratar_evento(E(pygame.MOUSEBUTTONDOWN, pos=(x, y), button=1))

    def quiz(self, questoes):
        """Abre o quiz com questões específicas (sem sorteio) para testes determinísticos."""
        self.app.ir("quiz")
        q = self.app.tela_atual
        q.iniciar(len(questoes))
        q.sorteadas = list(questoes)
        return q

    def responder(self, texto):
        self.digitar(texto)
        self.enter()

    @staticmethod
    def questao(nivel):
        return next(q for q in logica.BANCO_QUESTOES if q[3] == nivel)


class TestXpNoQuiz(Base):
    def test_acerto_na_primeira_da_xp_conforme_nivel(self):
        for nivel, esperado in (("Fácil", 10), ("Médio", 20), ("Difícil", 30)):
            self.app.dados.xp = self.app.dados.respondidas = self.app.dados.acertos = 0
            q = self.quiz([self.questao(nivel)])
            self.responder(str(q.sorteadas[0][1]).replace(".", ","))
            self.assertEqual(self.app.dados.xp, esperado, nivel)
            self.assertIn(f"+{esperado} XP", q.msg)

    def test_segunda_tentativa_vale_metade(self):
        q = self.quiz([self.questao("Médio")])
        self.responder("999")
        self.assertEqual(self.app.dados.xp, 0)           # errou a 1ª: ainda nada contabilizado
        self.assertEqual(self.app.dados.respondidas, 0)
        self.responder(str(q.sorteadas[0][1]).replace(".", ","))
        self.assertEqual(self.app.dados.xp, 10)

    def test_erro_final_nao_da_xp_mas_conta_resposta(self):
        self.quiz([self.questao("Fácil")])
        self.responder("999")
        self.responder("999")
        d = self.app.dados
        self.assertEqual((d.xp, d.respondidas, d.acertos), (0, 1, 0))

    def test_resposta_invalida_nao_conta(self):
        q = self.quiz([self.questao("Fácil")])
        self.enter()                                     # campo vazio
        self.assertEqual((self.app.dados.respondidas, q.tentativa), (0, 1))

    def test_xp_concedido_apenas_uma_vez(self):
        q = self.quiz([self.questao("Fácil"), self.questao("Médio")])
        certa = str(q.sorteadas[0][1]).replace(".", ",")
        self.responder(certa)
        xp = self.app.dados.xp
        q.responder()                                    # tentar reavaliar a mesma questão
        q.responder()
        q.concluir_questao(True)                         # chamada direta repetida
        self.assertEqual(self.app.dados.xp, xp)
        self.assertEqual(self.app.dados.respondidas, 1)
        self.enter()                                     # avança para a questão 2
        self.assertEqual(self.app.dados.xp, xp)

    def test_quiz_completo_soma_xp_e_estatisticas(self):
        q = self.quiz(list(logica.BANCO_QUESTOES))
        for _ in range(8):
            self.responder(str(q.sorteadas[q.i][1]).replace(".", ","))
            self.enter()
        d = self.app.dados
        self.assertEqual((d.xp, d.respondidas, d.acertos), (140, 8, 8))
        self.assertEqual((q.estado, q.xp_rodada), ("final", 140))
        self.avancar(1.0)                                # desenha a tela final
        self.assertEqual(progresso.nivel_do_xp(d.xp), 3)

    def test_matematica_do_quiz_inalterada(self):
        """Aceita 5, 5,0 e 5.00; rejeita 6 (mesma regra de antes)."""
        for resposta, ok in (("5", True), ("5,0", True), ("5.00", True), ("6", False)):
            self.app.dados.acertos = self.app.dados.respondidas = self.app.dados.xp = 0
            q = self.quiz([logica.BANCO_QUESTOES[0]])
            self.responder(resposta)
            if ok:
                self.assertEqual(self.app.dados.acertos, 1, resposta)
            else:
                self.assertEqual(q.tentativa, 2, resposta)


class TestNivel(Base):
    def test_subir_de_nivel_dispara_banner(self):
        self.app.dados.xp = 45
        self.app.xp_exibido = 45.0
        q = self.quiz([self.questao("Fácil")])
        self.responder(str(q.sorteadas[0][1]).replace(".", ","))
        self.assertEqual(progresso.nivel_do_xp(self.app.dados.xp), 2)
        self.assertIsNotNone(self.app.nivel_anim)
        self.assertEqual(self.app.nivel_anim["nivel"], 2)
        self.assertTrue(q.subiu_rodada)

    def test_sem_subida_sem_banner(self):
        q = self.quiz([self.questao("Fácil")])
        self.responder(str(q.sorteadas[0][1]).replace(".", ","))
        self.assertIsNone(self.app.nivel_anim)

    def test_banner_anima_e_termina(self):
        self.app.mostrar_nivel(5)
        self.assertEqual(len(self.app.nivel_anim["particulas"]), 22)    # limite fixo
        self.avancar(0.3)
        self.assertIsNotNone(self.app.nivel_anim)
        self.avancar(3.5)
        self.assertIsNone(self.app.nivel_anim)           # some sozinho
        self.assertFalse(m._estado_cursor["animando"])   # e o laço pode voltar a descansar

    def test_qualidade_baixa_sem_particulas(self):
        self.app.mudar_config("qualidade", "baixa")
        self.app.mostrar_nivel(3)
        self.assertEqual(self.app.nivel_anim["particulas"], [])
        self.avancar(0.5)

    def test_barra_de_xp_anima_ate_o_valor_real(self):
        self.app.dados.xp = 200
        anteriores = []
        for _ in range(400):
            self.avancar(1 / 60, 1 / 60)
            anteriores.append(self.app.xp_exibido)
        self.assertTrue(all(b >= a for a, b in zip(anteriores, anteriores[1:])))   # só sobe
        self.assertTrue(0 < anteriores[5] < 200)                                    # passa por valores intermediários
        self.assertEqual(self.app.xp_exibido, 200.0)                                # termina exato

    def test_barra_de_xp_imediata_na_qualidade_baixa(self):
        self.app.mudar_config("qualidade", "baixa")
        self.app.dados.xp = 90
        self.avancar(1 / 60)
        self.assertEqual(self.app.xp_exibido, 90.0)

    def test_fracao_da_barra_cruza_nivel(self):
        p, frac = m.fracao_xp(49.5)
        self.assertEqual(p.nivel, 1)
        self.assertGreater(frac, 0.98)
        p, frac = m.fracao_xp(50.0)
        self.assertEqual((p.nivel, frac), (2, 0.0))
        self.assertEqual(m.fracao_xp(10 ** 9)[1], 1.0)


class TestSalvamento(Base):
    def test_xp_e_gravado_adiado_e_em_uma_unica_escrita(self):
        q = self.quiz(list(logica.BANCO_QUESTOES[:3]))
        base = self.escritas
        for _ in range(2):
            self.responder(str(q.sorteadas[q.i][1]).replace(".", ","))
            self.enter()
            self.avancar(0.1)                            # vários quadros: não grava neles
        self.assertEqual(self.escritas, base)            # nada gravado ainda
        self.assertIsNotNone(self.app.salvar_em)
        self.app.salvar_se_pendente()                    # prazo ainda não venceu
        self.assertEqual(self.escritas, base)
        self.relogio[0] += 2.0
        self.app.salvar_se_pendente()
        self.assertEqual(self.escritas, base + 1)        # UMA gravação cobre as 2 respostas
        self.assertIsNone(self.app.salvar_em)
        self.assertEqual(configuracao.carregar(self.caminho).respondidas, 2)
        self.app.salvar_se_pendente()
        self.assertEqual(self.escritas, base + 1)        # sem pendência: não grava de novo

    def test_desenhar_quadros_nunca_grava(self):
        base = self.escritas
        self.app.ir("perfil")
        self.avancar(2.0)
        self.assertEqual(self.escritas, base)

    def test_fim_do_quiz_grava_na_hora(self):
        q = self.quiz([self.questao("Fácil")])
        base = self.escritas
        self.responder(str(q.sorteadas[0][1]).replace(".", ","))
        self.enter()                                     # "Ver resultado"
        self.assertGreater(self.escritas, base)
        r = configuracao.carregar(self.caminho)
        self.assertEqual((r.xp, r.respondidas, r.acertos, r.historico), (10, 1, 1, [[1, 1]]))

    def test_encerrar_grava_pendencias(self):
        q = self.quiz([self.questao("Médio")])
        self.responder(str(q.sorteadas[0][1]).replace(".", ","))
        self.app.encerrar()
        self.assertEqual(configuracao.carregar(self.caminho).xp, 20)

    def test_progresso_continua_apos_reabrir(self):
        q = self.quiz([self.questao("Difícil")])
        self.responder(str(q.sorteadas[0][1]).replace(".", ","))
        self.app.encerrar()
        app2 = m.App(caminho_dados=self.caminho)
        self.assertEqual((app2.dados.xp, app2.dados.respondidas), (30, 1))
        self.assertEqual(app2.xp_exibido, 30.0)          # barra já abre no valor salvo (sem animar do zero)


class TestPerfil(Base):
    def test_menu_abre_perfil_por_cartao_atalho_e_chip(self):
        self.app.ir("menu")
        self.avancar(0.1)
        self.clique(*self.app.tela_atual.cartao_perfil.center)
        self.assertEqual(self.app.chave, "perfil")
        self.app.ir("menu")
        self.app.tratar_evento(E(pygame.KEYDOWN, key=ord("p"), unicode="p"))
        self.assertEqual(self.app.chave, "perfil")
        self.app.ir("teoria")
        self.avancar(0.1)
        self.clique(*self.app.rect_chip.center)
        self.assertEqual(self.app.chave, "perfil")

    def test_opcoes_antigas_do_menu_continuam(self):
        self.app.ir("menu")
        itens = [i[3] for i in m.ITENS_MENU]
        self.assertEqual(itens, ["teoria", "pitagoras", "trigonometria", "tabela",
                                 "ternas", "quiz", "historico", "sair"])
        self.assertEqual(len(self.app.tela_atual.cartoes), 8)

    def test_trocar_nome_salva(self):
        self.app.nome = "Ana"
        self.app.ir("perfil")
        t = self.app.tela_atual
        self.assertEqual(t.campo.texto, "Ana")           # começa com o nome atual
        t.campo.ativo = True
        t.campo.texto = ""
        self.digitar("Zé do XP")
        self.enter()
        self.assertEqual(self.app.nome, "Zé do XP")
        self.assertEqual(configuracao.carregar(self.caminho).nome, "Zé do XP")
        self.assertEqual(t.aviso, "Nome salvo!")

    def test_nome_vazio_e_recusado(self):
        self.app.nome = "Ana"
        self.app.ir("perfil")
        t = self.app.tela_atual
        t.campo.texto = "   "
        self.clique(*t.btn_salvar.rect.center)
        self.assertEqual(self.app.nome, "Ana")
        self.assertIn("Digite", t.aviso)

    def test_estatisticas_mostradas(self):
        d = self.app.dados
        d.respondidas, d.acertos, d.xp = 10, 7, 130
        d.historico.append([3, 5])
        self.app.ir("perfil")
        est = self.app.tela_atual.estatisticas()
        self.assertEqual([(r, v) for r, v, _ in est],
                         [("Questões respondidas", 10), ("Acertos", 7),
                          ("Taxa de acerto", 70.0), ("Quizzes concluídos", 1)])
        self.avancar(1.5)

    def test_perfil_vazio_nao_quebra(self):
        self.app.ir("perfil")
        self.assertEqual(self.app.tela_atual.estatisticas()[2][1], 0)
        self.avancar(1.0)

    def test_perfil_em_nivel_maximo(self):
        self.app.dados.xp = progresso.xp_para_nivel(progresso.NIVEL_MAXIMO) + 10
        self.app.xp_exibido = float(self.app.dados.xp)
        self.app.ir("perfil")
        self.avancar(0.5)
        self.app.ir("menu")
        self.avancar(0.5)

    def test_esc_sai_do_perfil_e_chip_nao_abre_duas_vezes(self):
        self.app.ir("perfil")
        self.avancar(0.1)
        self.clique(*self.app.rect_chip.center)          # já está no perfil: não recarrega
        self.assertEqual(self.app.chave, "perfil")
        self.app.tratar_evento(E(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        self.assertEqual(self.app.chave, "menu")


class TestCampoTexto(Base):
    def test_nome_largo_nao_passa_da_caixa(self):
        self.app.ir("perfil")
        t = self.app.tela_atual
        t.campo.ativo = True
        t.campo.texto = ""
        self.digitar("W" * 20)
        self.assertLess(len(t.campo.texto), 20)          # parou quando não coube
        self.assertTrue(t.campo.cabe(t.campo.texto))
        self.digitar("i")                                # letra estreita ainda pode caber ou não, mas nunca estoura
        self.assertTrue(t.campo.cabe(t.campo.texto))

    def test_nome_curto_digita_normalmente(self):
        self.app.ir("perfil")
        t = self.app.tela_atual
        t.campo.ativo = True
        t.campo.texto = ""
        self.digitar("Maria Clara")
        self.assertEqual(t.campo.texto, "Maria Clara")

    def test_numeros_das_calculadoras_continuam_aceitos(self):
        self.app.ir("pitagoras")
        t = self.app.tela_atual
        self.digitar("12345,6789")
        self.assertEqual(t.campos[0].texto, "12345,6789")

    @unittest.skipUnless(USANDO_FAKE, "usa as métricas do simulador")
    def test_texto_salvo_longo_e_exibido_dentro_do_campo(self):
        self.app.nome = "W" * 20                          # veio de um arquivo antigo
        self.app.ir("perfil")
        pygame.LOG.clear()
        self.avancar(0.1)
        campo = self.app.tela_atual.campo
        larguras = [w for (t, x, y, w) in pygame.LOG if t and set(t) == {"W"}]
        self.assertTrue(larguras)
        self.assertTrue(all(w <= campo.rect.w - 58 for w in larguras))


class TestAnimacoes(Base):
    def test_feedback_do_quiz_balanca_ao_errar_e_para(self):
        q = self.quiz([self.questao("Fácil")])
        x_inicial = q.campo.rect.x
        self.responder("999")
        self.relogio[0] += 0.05
        deslocamentos = {q.deslocamento_erro()}
        self.relogio[0] += 0.05
        deslocamentos.add(q.deslocamento_erro())
        self.assertTrue(any(d != 0 for d in deslocamentos))
        self.relogio[0] += 1.0
        self.assertEqual(q.deslocamento_erro(), 0)       # termina
        self.avancar(0.5)
        self.assertEqual(q.campo.rect.x, x_inicial)      # o campo volta ao lugar

    def test_acerto_gera_xp_flutuante_que_some(self):
        q = self.quiz([self.questao("Fácil")])
        self.responder(str(q.sorteadas[0][1]).replace(".", ","))
        self.assertEqual(len(q.flutuantes), 1)
        self.avancar(0.5)
        self.assertEqual(len(q.flutuantes), 1)
        self.avancar(1.5)
        self.assertEqual(q.flutuantes, [])

    def test_animacoes_nao_bloqueiam_a_interacao(self):
        """Durante o banner de nível, o aluno já pode digitar e responder."""
        self.app.dados.xp = 49
        q = self.quiz([self.questao("Fácil"), self.questao("Médio")])
        self.responder(str(q.sorteadas[0][1]).replace(".", ","))     # sobe de nível
        self.assertIsNotNone(self.app.nivel_anim)
        self.avancar(0.2)
        self.enter()                                     # próxima questão, com o banner ainda ativo
        self.assertEqual(q.i, 1)
        self.responder(str(q.sorteadas[1][1]).replace(".", ","))
        self.assertEqual(self.app.dados.respondidas, 2)

    def test_transicao_entre_telas_e_liberada(self):
        self.app.ir("menu")
        self.avancar(0.5)
        self.app.ir("teoria")
        self.assertIsNotNone(self.app.anterior)          # guardou a tela de origem
        self.assertGreater(self.app.fade, 0)
        self.avancar(0.5)
        self.assertEqual(self.app.fade, 0)
        self.avancar(0.05)
        self.assertIsNone(self.app.anterior)             # memória liberada

    def test_transicao_desligada_na_qualidade_baixa(self):
        self.app.mudar_config("qualidade", "baixa")
        self.app.ir("menu")
        self.app.ir("teoria")
        self.assertEqual(self.app.fade, 0)
        self.assertIsNone(self.app.anterior)

    def test_entrada_do_menu_termina_e_o_laco_descansa(self):
        self.app.ir("menu")
        self.avancar(1.0)
        self.assertFalse(m._estado_cursor["animando"])

    def test_botoes_continuam_animando_com_dt(self):
        b = m.Botao((10, 10, 100, 40), "x")
        pygame.mouse.pos = (20, 20) if hasattr(pygame.mouse, "pos") else None
        if USANDO_FAKE:
            self.app.ir("menu")
            tela = self.app.janela
            m._estado_cursor["dt"] = 1 / 60
            for _ in range(5):
                b.desenhar(tela)
            self.assertGreater(b.hover, 0)
            pygame.mouse.pos = (0, 0)


@unittest.skipUnless(USANDO_FAKE, "mede larguras de texto com o simulador (PIL)")
class TestLayout(Base):
    def test_nada_fora_da_janela_com_nome_longo_e_nivel_alto(self):
        self.app.nome = "W" * 20
        self.app.dados.xp = progresso.xp_para_nivel(45) + 7
        self.app.xp_exibido = float(self.app.dados.xp)
        pygame.LOG.clear()
        for chave in m.TELAS:
            self.app.ir(chave)
            self.avancar(0.2)
        fora = [(t, round(x), w) for (t, x, y, w) in pygame.LOG if x < 0 or x + w > 1000]
        self.assertEqual(fora, [])

    def test_textos_do_perfil_cabem_nos_paineis(self):
        self.app.dados.xp = 7777
        self.app.xp_exibido = 7777.0
        pygame.LOG.clear()
        self.app.ir("perfil")
        self.avancar(1.0)
        # painel direito (x 620..960, y 92..660): nenhum texto pode passar da borda interna (944)
        direita = [(t, round(x), round(y), w) for (t, x, y, w) in pygame.LOG
                   if 92 < y < 665 and x >= 640 and x + w > 944]
        self.assertEqual(direita, [])


if __name__ == "__main__":
    unittest.main()
