# -*- coding: utf-8 -*-
import math, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import logica as L


class TestCalculos(unittest.TestCase):
    def test_hipotenusa(self):
        self.assertEqual(L.calcular_hipotenusa(3, 4), 5)
        self.assertAlmostEqual(L.calcular_hipotenusa(1, 1), math.sqrt(2))

    def test_cateto(self):
        self.assertAlmostEqual(L.calcular_cateto(13, 5), 12)
        self.assertIsNone(L.calcular_cateto(5, 5))      # hipotenusa não é o maior lado
        self.assertIsNone(L.calcular_cateto(3, 5))

    def test_triangulo_retangulo(self):
        self.assertTrue(L.eh_triangulo_retangulo(5, 3, 4))      # ordem não importa
        self.assertFalse(L.eh_triangulo_retangulo(3, 4, 6))

    def test_razoes(self):
        r = L.calcular_razoes(3, 4)
        self.assertAlmostEqual(r["hipotenusa"], 5)
        self.assertAlmostEqual(r["seno"], 0.6)
        self.assertAlmostEqual(r["cosseno"], 0.8)
        self.assertAlmostEqual(r["tangente"], 0.75)
        self.assertAlmostEqual(r["angulo"], 36.8699, places=3)
        self.assertAlmostEqual(r["seno"] ** 2 + r["cosseno"] ** 2, 1)

    def test_lados_por_angulo(self):
        op, adj = L.lados_por_angulo(30, 20)
        self.assertAlmostEqual(op, 10)
        self.assertAlmostEqual(adj, 20 * math.cos(math.radians(30)))

    def test_ternas(self):
        self.assertEqual(L.gerar_ternas_pitagoricas(20),
                         [[3, 4, 5], [5, 12, 13], [6, 8, 10], [8, 15, 17], [9, 12, 15], [12, 16, 20]])
        self.assertEqual(L.gerar_ternas_pitagoricas(4), [])
        for a, b, c in L.gerar_ternas_pitagoricas(100):
            self.assertEqual(a * a + b * b, c * c)
            self.assertLessEqual(c, 100)

    def test_tabela_notaveis(self):
        t = L.tabela_angulos_notaveis()
        self.assertEqual([l[0] for l in t], [30, 45, 60])
        self.assertAlmostEqual(t[0][1], 0.5)
        self.assertAlmostEqual(t[0][1], t[2][2])       # sen30 = cos60
        self.assertAlmostEqual(t[1][3], 1)


class TestTexto(unittest.TestCase):
    def test_formatar(self):
        self.assertEqual(L.formatar_numero(3.14159, 2), "3,14")
        self.assertEqual(L.formatar_numero(5, 0), "5")

    def test_ler_positivo(self):
        self.assertEqual(L.ler_positivo("4,5", "x"), (4.5, None))
        self.assertEqual(L.ler_positivo(" 7 ", "x"), (7.0, None))
        for ruim in ("", "abc", ".", "0", "-3"):
            valor, erro = L.ler_positivo(ruim, "Lado")
            self.assertIsNone(valor, ruim)
            self.assertTrue(erro, ruim)

    def test_classificar(self):
        self.assertEqual(L.classificar_desempenho(5, 5)[1], "otimo")
        self.assertEqual(L.classificar_desempenho(7, 10)[1], "bom")
        self.assertEqual(L.classificar_desempenho(5, 10)[1], "regular")
        self.assertEqual(L.classificar_desempenho(1, 10)[1], "baixo")


class TestBancoQuestoes(unittest.TestCase):
    """Confere se cada resposta do banco está matematicamente correta."""
    ESPERADO = {
        "Catetos 3 e 4": lambda: L.calcular_hipotenusa(3, 4),
        "Catetos 6 e 8": lambda: L.calcular_hipotenusa(6, 8),
        "Hipotenusa 13 e um cateto 5": lambda: L.calcular_cateto(13, 5),
        "Hipotenusa 10 e um cateto 6": lambda: L.calcular_cateto(10, 6),
        "sen(30°)": lambda: math.sin(math.radians(30)),
        "cos(60°)": lambda: math.cos(math.radians(60)),
        "Hipotenusa 20 e ângulo de 30°": lambda: L.lados_por_angulo(30, 20)[0],
        "Cateto oposto 7 e cateto adjacente 7": lambda: L.calcular_razoes(7, 7)["tangente"],
    }

    def test_respostas(self):
        self.assertEqual(len(L.BANCO_QUESTOES), len(self.ESPERADO))
        for enunciado, resposta, dica, nivel in L.BANCO_QUESTOES:
            chave = next(k for k in self.ESPERADO if k in enunciado)
            self.assertAlmostEqual(resposta, self.ESPERADO[chave](), places=6, msg=enunciado)
            self.assertIn(nivel, ("Fácil", "Médio", "Difícil"))
            self.assertTrue(dica)


if __name__ == "__main__":
    unittest.main()
