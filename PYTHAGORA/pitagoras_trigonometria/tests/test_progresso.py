# -*- coding: utf-8 -*-
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import progresso as P
from configuracao import Dados


class TestNiveis(unittest.TestCase):
    def test_limiares(self):
        self.assertEqual([P.xp_para_nivel(n) for n in (1, 2, 3, 4, 5)], [0, 50, 125, 225, 350])
        self.assertEqual(P.custo_nivel(1), 50)
        self.assertEqual(P.custo_nivel(2), 75)

    def test_nivel_do_xp(self):
        casos = {0: 1, 49: 1, 50: 2, 124: 2, 125: 3, 224: 3, 225: 4, 10 ** 9: P.NIVEL_MAXIMO}
        for xp, nivel in casos.items():
            self.assertEqual(P.nivel_do_xp(xp), nivel, xp)

    def test_consistencia_entre_funcoes(self):
        for n in range(1, 60):
            self.assertEqual(P.nivel_do_xp(P.xp_para_nivel(n)), n)
            self.assertEqual(P.nivel_do_xp(P.xp_para_nivel(n) - 1), max(1, n - 1))
            self.assertEqual(P.xp_para_nivel(n + 1) - P.xp_para_nivel(n), P.custo_nivel(n))

    def test_progresso_barra(self):
        p = P.progresso(75)                              # nível 2 (50..125): 25 de 75
        self.assertEqual((p.nivel, p.xp_no_nivel, p.xp_necessario), (2, 25, 75))
        self.assertAlmostEqual(p.fracao, 25 / 75)
        self.assertEqual(P.progresso(0).fracao, 0.0)
        self.assertEqual(P.progresso(-30).nivel, 1)      # valor ruim não quebra
        maximo = P.progresso(P.xp_para_nivel(P.NIVEL_MAXIMO) + 500)
        self.assertEqual((maximo.nivel, maximo.xp_necessario, maximo.fracao), (P.NIVEL_MAXIMO, 0, 1.0))

    def test_titulos(self):
        self.assertEqual(P.titulo_do_nivel(1), "Iniciante")
        self.assertEqual(P.titulo_do_nivel(4), "Aprendiz")
        self.assertEqual(P.titulo_do_nivel(99), "Mestre de Pitágoras")


class TestXpPorResposta(unittest.TestCase):
    def test_valores(self):
        self.assertEqual([P.xp_da_resposta(n) for n in ("Fácil", "Médio", "Difícil")], [10, 20, 30])
        self.assertEqual([P.xp_da_resposta(n, 2) for n in ("Fácil", "Médio", "Difícil")], [5, 10, 15])
        self.assertEqual(P.xp_da_resposta("Desconhecido"), P.XP_PADRAO)

    def test_registrar_acerto(self):
        d = Dados()
        r = P.registrar_resposta(d, True, "Médio", 1)
        self.assertEqual((r.xp_ganho, d.xp, d.respondidas, d.acertos), (20, 20, 1, 1))
        self.assertFalse(r.subiu)

    def test_registrar_erro_nao_da_xp(self):
        d = Dados()
        r = P.registrar_resposta(d, False, "Difícil", 2)
        self.assertEqual((r.xp_ganho, d.xp, d.respondidas, d.acertos), (0, 0, 1, 0))

    def test_subida_de_nivel(self):
        d = Dados(xp=45)
        r = P.registrar_resposta(d, True, "Fácil", 1)    # 45 + 10 = 55 -> nível 2
        self.assertTrue(r.subiu)
        self.assertEqual((r.nivel_antes, r.nivel_depois), (1, 2))

    def test_subir_varios_niveis_de_uma_vez(self):
        d = Dados(xp=120)
        r = P.registrar_resposta(d, True, "Difícil", 1)  # 150 -> nível 3
        self.assertEqual((r.nivel_antes, r.nivel_depois), (2, 3))

    def test_total_maximo_do_banco_de_questoes(self):
        import logica
        total = sum(P.xp_da_resposta(q[3]) for q in logica.BANCO_QUESTOES)
        self.assertEqual(total, 140)                     # 3 fáceis + 4 médias + 1 difícil


if __name__ == "__main__":
    unittest.main()
