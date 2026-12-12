# -*- coding: utf-8 -*-
import json, os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import configuracao as C


class TestConfiguracao(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.caminho = Path(self.pasta.name) / "sub" / "dados.json"
        C.LOG.disabled = True

    def tearDown(self):
        C.LOG.disabled = False
        self.pasta.cleanup()

    def test_padroes(self):
        d = C.carregar(self.caminho)                     # arquivo inexistente
        self.assertEqual((d.config.qualidade, d.config.fps), ("alta", 60))
        m = C.carregar(self.caminho, movel=True)
        self.assertEqual((m.config.qualidade, m.config.fps), ("media", 30))
        self.assertEqual((d.nome, d.historico), ("", []))

    def test_ida_e_volta(self):
        d = C.Dados(C.Config("baixa", 30, "sempre", True), "Ana", [[3, 5], [5, 5]])
        C.salvar(d, self.caminho)
        r = C.carregar(self.caminho)
        self.assertEqual(r, d)
        self.assertFalse(self.caminho.with_suffix(".tmp").exists())   # gravação atômica

    def test_arquivo_corrompido(self):
        self.caminho.parent.mkdir(parents=True)
        self.caminho.write_text("{isso não é json", encoding="utf-8")
        self.assertEqual(C.carregar(self.caminho).config, C.Config())

    def test_formato_inesperado(self):
        self.caminho.parent.mkdir(parents=True)
        self.caminho.write_text("[1, 2, 3]", encoding="utf-8")
        self.assertEqual(C.carregar(self.caminho).nome, "")

    def test_valores_invalidos_voltam_ao_padrao(self):
        self.caminho.parent.mkdir(parents=True)
        self.caminho.write_text(json.dumps({
            "config": {"qualidade": "ultra", "fps": 144, "teclado": "x", "tela_cheia": "sim"},
            "nome": 123,
            "historico": [[3, 5], [9, 5], [1, 0], "x", [2, 4, 6], [True, 1], [-1, 3], [0, 3]]}),
            encoding="utf-8")
        d = C.carregar(self.caminho)
        self.assertEqual(d.config, C.Config())
        self.assertEqual(d.nome, "")
        self.assertEqual(d.historico, [[3, 5], [0, 3]])

    def test_valor_parcialmente_valido(self):
        self.caminho.parent.mkdir(parents=True)
        self.caminho.write_text(json.dumps({"config": {"qualidade": "baixa", "fps": 99}}), encoding="utf-8")
        c = C.carregar(self.caminho).config
        self.assertEqual((c.qualidade, c.fps), ("baixa", 60))

    def test_nome_limitado(self):
        d = C.Dados(C.Config(), "  " + "a" * 50 + "  ", [])
        C.salvar(d, self.caminho)
        self.assertEqual(len(C.carregar(self.caminho).nome), C.TAMANHO_MAX_NOME)

    def test_historico_limitado(self):
        d = C.Dados(C.Config(), "", [[1, 2]] * (C.LIMITE_HISTORICO + 50))
        C.salvar(d, self.caminho)
        self.assertEqual(len(C.carregar(self.caminho).historico), C.LIMITE_HISTORICO)

    def test_perfis_cobrem_todas_as_qualidades(self):
        for q in C.QUALIDADES:
            self.assertEqual(set(C.PERFIS[q]), {"sombras", "fade", "fundo", "hover_anim"})

    def test_perfil_ida_e_volta(self):
        d = C.Dados(C.Config(), "Ana", [[3, 5]], xp=320, respondidas=40, acertos=31)
        C.salvar(d, self.caminho)
        r = C.carregar(self.caminho)
        self.assertEqual((r.xp, r.respondidas, r.acertos), (320, 40, 31))
        self.assertEqual(r, d)

    def test_arquivo_antigo_sem_campos_de_perfil(self):
        self.caminho.parent.mkdir(parents=True)
        self.caminho.write_text(json.dumps({"nome": "Bia", "historico": [[1, 2]]}), encoding="utf-8")
        d = C.carregar(self.caminho)
        self.assertEqual((d.nome, d.xp, d.respondidas, d.acertos), ("Bia", 0, 0, 0))

    def test_contadores_invalidos_viram_zero(self):
        self.caminho.parent.mkdir(parents=True)
        self.caminho.write_text(json.dumps({"xp": -5, "respondidas": "10", "acertos": True}), encoding="utf-8")
        d = C.carregar(self.caminho)
        self.assertEqual((d.xp, d.respondidas, d.acertos), (0, 0, 0))

    def test_acertos_nunca_maior_que_respondidas(self):
        self.caminho.parent.mkdir(parents=True)
        self.caminho.write_text(json.dumps({"xp": 10, "respondidas": 3, "acertos": 9}), encoding="utf-8")
        self.assertEqual(C.carregar(self.caminho).acertos, 3)

    def test_xp_absurdo_e_limitado(self):
        self.caminho.parent.mkdir(parents=True)
        self.caminho.write_text(json.dumps({"xp": 10 ** 15, "respondidas": 5, "acertos": 5}), encoding="utf-8")
        self.assertEqual(C.carregar(self.caminho).xp, C.LIMITE_CONTADOR)

    def test_falha_de_escrita_levanta_oserror(self):
        bloqueio = Path(self.pasta.name) / "arquivo"
        bloqueio.write_text("x")                         # um arquivo no lugar da pasta
        with self.assertRaises(OSError):
            C.salvar(C.Dados(), bloqueio / "dados.json")


if __name__ == "__main__":
    unittest.main()
