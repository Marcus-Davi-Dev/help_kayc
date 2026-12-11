# -*- coding: utf-8 -*-
"""Banco SQLite do Pythagora: esquema, persistência, transações, segurança e migração do JSON."""
import hashlib, json, os, sqlite3, sys, tempfile, time, unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import banco as B
import configuracao as C
import progresso as P


def sha(caminho):
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()


class Base(unittest.TestCase):
    def setUp(self):
        C.LOG.disabled = True
        self.pasta = tempfile.TemporaryDirectory()
        self.dir = Path(self.pasta.name)
        self.db = self.dir / "pythagora.db"
        self.b = B.Banco(self.db)

    def tearDown(self):
        self.b.fechar()
        C.LOG.disabled = False
        self.pasta.cleanup()

    def reabrir(self):
        self.b.fechar()
        self.b = B.Banco(self.db)
        return self.b


class TestEsquema(Base):
    def test_tabelas_criadas(self):
        nomes = {l[0] for l in self.b.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for t in ("meta", "jogadores", "progresso", "configuracoes", "quizzes", "aprendizagem"):
            self.assertIn(t, nomes)
        self.assertEqual(self.b._meta("versao_esquema"), "1")

    def test_chaves_estrangeiras_ligadas(self):
        self.assertEqual(self.b.conn.execute("PRAGMA foreign_keys").fetchone()[0], 1)

    def test_abrir_duas_vezes_nao_duplica_nada(self):
        self.b.criar_jogador("Ana")
        b2 = self.reabrir()
        self.assertEqual(len(b2.listar_jogadores()), 1)

    def test_restricoes_do_esquema(self):
        jid = self.b.criar_jogador("Ana")
        with self.assertRaises(sqlite3.IntegrityError):          # acertos > total
            self.b.conn.execute("INSERT INTO quizzes(jogador_id, acertos, total, realizado_em) VALUES (?,?,?,?)",
                                (jid, 9, 5, "x"))
        with self.assertRaises(sqlite3.IntegrityError):          # jogador inexistente
            self.b.conn.execute("INSERT INTO quizzes(jogador_id, acertos, total, realizado_em) VALUES (?,?,?,?)",
                                (999, 1, 5, "x"))
        with self.assertRaises(sqlite3.IntegrityError):          # xp negativo
            self.b.conn.execute("UPDATE progresso SET xp = -1 WHERE jogador_id = ?", (jid,))


class TestJogadores(Base):
    def test_criar_consultar_listar(self):
        a = self.b.criar_jogador("Ana")
        b = self.b.criar_jogador("Bia")
        self.assertNotEqual(a, b)
        self.assertEqual(self.b.buscar_id("ana"), a)              # sem diferenciar maiúsculas
        self.assertEqual({n for _, n, _, _ in self.b.listar_jogadores()}, {"Ana", "Bia"})

    def test_nome_unico_sem_diferenciar_maiusculas(self):
        self.b.criar_jogador("Ana")
        with self.assertRaises(sqlite3.IntegrityError):
            self.b.criar_jogador("ANA")

    def test_renomear_e_conflito(self):
        a = self.b.criar_jogador("Ana")
        self.b.criar_jogador("Bia")
        self.assertTrue(self.b.renomear_jogador(a, "Ana Clara"))
        self.assertFalse(self.b.renomear_jogador(a, "bia"))
        self.assertEqual(self.b.buscar_id("Ana Clara"), a)
        self.assertTrue(self.b.nome_em_uso("BIA"))
        self.assertFalse(self.b.nome_em_uso("Ana Clara", exceto_id=a))

    def test_excluir_remove_tudo_em_cascata(self):
        d = self.b.entrar("Ana", C.Config())
        d.xp, d.respondidas, d.acertos = 80, 4, 3
        d.historico.append([3, 5])
        d.aprendizagem["Fácil"] = [2, 2]
        self.b.salvar_dados(d)
        self.b.excluir_jogador(d.jogador_id)
        for tabela in ("jogadores", "progresso", "quizzes", "aprendizagem"):
            self.assertEqual(self.b.conn.execute(f"SELECT COUNT(*) FROM {tabela}").fetchone()[0], 0, tabela)
        self.assertIsNone(self.b.jogador_atual_id())

    def test_datas_de_criacao_e_ultima_sessao(self):
        d = self.b.entrar("Ana", C.Config())
        self.assertRegex(d.criado_em, r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d$")
        self.assertTrue(d.ultima_sessao)


class TestPersistencia(Base):
    def test_progresso_completo_sobrevive_a_fechar_e_reabrir(self):
        d = self.b.entrar("Ana", C.Config(tema="escuro", qualidade="baixa", fps=30))
        P.registrar_resposta(d, True, "Fácil", 1)
        P.registrar_resposta(d, True, "Médio", 1)
        P.registrar_resposta(d, False, "Difícil", 2)
        P.registrar_resposta(d, True, "Fácil", 2)
        d.historico.append([3, 4])
        self.b.salvar_dados(d)
        r = self.reabrir().carregar_dados()
        self.assertEqual((r.nome, r.xp, r.respondidas, r.acertos, r.incorretas), ("Ana", 10 + 20 + 5, 4, 3, 1))
        self.assertEqual((r.sequencia_atual, r.maior_sequencia), (1, 2))
        self.assertEqual(r.aprendizagem, {"Fácil": [2, 2], "Médio": [1, 1], "Difícil": [1, 0]})
        self.assertEqual(r.historico, [[3, 4]])
        self.assertEqual((r.config.tema, r.config.qualidade, r.config.fps), ("escuro", "baixa", 30))
        self.assertEqual(r.jogador_id, d.jogador_id)

    def test_nivel_e_gravado(self):
        d = self.b.entrar("Ana", C.Config())
        d.xp = 130
        self.b.salvar_dados(d)
        nivel = self.b.conn.execute("SELECT nivel FROM progresso WHERE jogador_id = ?", (d.jogador_id,)).fetchone()[0]
        self.assertEqual(nivel, 3)

    def test_historico_so_cresce_sem_duplicar(self):
        d = self.b.entrar("Ana", C.Config())
        d.historico.append([1, 2])
        self.b.salvar_dados(d)
        self.b.salvar_dados(d)                                    # salvar de novo não repete
        d.historico.append([2, 2])
        self.b.salvar_dados(d)
        self.assertEqual(self.reabrir().carregar_dados().historico, [[1, 2], [2, 2]])

    def test_apagar_historico_mantem_xp(self):
        d = self.b.entrar("Ana", C.Config())
        d.xp = 60
        d.historico.extend([[1, 2], [2, 2]])
        self.b.salvar_dados(d)
        self.b.apagar_historico(d)
        self.assertEqual(d.historico, [])
        r = self.reabrir().carregar_dados()
        self.assertEqual((r.historico, r.xp), ([], 60))

    def test_lista_esvaziada_por_fora_tambem_e_refeita(self):
        d = self.b.entrar("Ana", C.Config())
        d.historico.extend([[1, 2], [2, 2]])
        self.b.salvar_dados(d)
        d.historico.clear()
        self.b.salvar_dados(d)
        self.assertEqual(self.reabrir().carregar_dados().historico, [])

    def test_renomear_pelo_salvar(self):
        d = self.b.entrar("Ana", C.Config())
        d.nome = "Ana Clara"
        self.b.salvar_dados(d)
        self.assertEqual(self.reabrir().carregar_dados().nome, "Ana Clara")
        self.assertEqual(len(self.b.listar_jogadores()), 1)

    def test_renomear_para_nome_de_outro_mantem_o_antigo(self):
        self.b.criar_jogador("Bia")
        d = self.b.entrar("Ana", C.Config())
        d.nome = "BIA"
        self.b.salvar_dados(d)
        self.assertEqual(d.nome, "Ana")

    def test_sem_jogador_salva_so_a_configuracao(self):
        d = C.Dados(config=C.Config(tema="escuro"))
        self.b.salvar_dados(d)
        r = self.reabrir().carregar_dados()
        self.assertEqual((r.nome, r.jogador_id, r.config.tema), ("", 0, "escuro"))
        self.assertEqual(self.b.listar_jogadores(), [])

    def test_nome_sem_id_cria_ou_reaproveita(self):
        d = C.Dados(config=C.Config(), nome="Caio")              # como App.nome = "Caio"
        d.xp = 10
        self.b.salvar_dados(d)
        self.assertTrue(d.jogador_id)
        d2 = C.Dados(config=C.Config(), nome="caio")
        d2.xp = 20
        self.b.salvar_dados(d2)
        self.assertEqual(len(self.b.listar_jogadores()), 1)      # mesmo jogador, não duplicou

    def test_login_alterna_entre_jogadores(self):
        a = self.b.entrar("Ana", C.Config())
        a.xp = 100
        self.b.salvar_dados(a)
        b = self.b.entrar("Bia", C.Config())
        self.assertEqual(b.xp, 0)
        a2 = self.b.entrar("ana", C.Config())
        self.assertEqual((a2.nome, a2.xp), ("Ana", 100))
        self.assertEqual(self.reabrir().carregar_dados().nome, "Ana")        # jogador atual lembrado

    def test_configuracao_invalida_no_banco_volta_ao_padrao(self):
        with self.b.conn:
            self.b.conn.execute("INSERT OR REPLACE INTO configuracoes VALUES ('tema', '\"neon\"')")
            self.b.conn.execute("INSERT OR REPLACE INTO configuracoes VALUES ('fps', '999')")
            self.b.conn.execute("INSERT OR REPLACE INTO configuracoes VALUES ('qualidade', 'lixo{')")
            self.b.conn.execute("INSERT OR REPLACE INTO configuracoes VALUES ('desconhecida', '1')")
        c = self.b.carregar_config()
        self.assertEqual((c.tema, c.fps, c.qualidade), ("claro", 60, "alta"))

    def test_config_padrao_do_celular(self):
        c = self.b.carregar_config(movel=True)
        self.assertEqual((c.qualidade, c.fps), ("media", 30))


class TestSeguranca(Base):
    def test_sql_injection_vira_apenas_texto(self):
        perigoso = "x'); DROP TABLE jogadores;--"
        d = self.b.entrar(perigoso, C.Config())
        self.assertEqual(d.nome, perigoso)
        self.assertEqual(self.b.buscar_id(perigoso), d.jogador_id)
        self.assertIsNotNone(self.b.conn.execute("SELECT 1 FROM jogadores").fetchone())   # tabela intacta
        self.assertFalse(self.b.renomear_jogador(d.jogador_id, perigoso + "") is False)

    def test_nomes_com_acentos_e_emoji(self):
        for nome in ("José", "Zoë", "李雷", "Ana 🙂"):
            self.assertEqual(self.b.entrar(nome, C.Config()).nome, nome)

    def test_transacao_tudo_ou_nada(self):
        d = self.b.entrar("Ana", C.Config())
        d.xp, d.respondidas, d.acertos = 50, 5, 4
        self.b.salvar_dados(d)
        d.xp, d.respondidas = 999, 8
        d.aprendizagem["Fácil"] = [-1, -1]                       # viola o CHECK no meio da gravação
        with self.assertRaises(sqlite3.IntegrityError):
            self.b.salvar_dados(d)
        r = self.reabrir().carregar_dados()
        self.assertEqual((r.xp, r.respondidas), (50, 5))         # nada da gravação falha ficou

    def test_uma_conexao_reaproveitada(self):
        conexao = self.b.conn
        d = self.b.entrar("Ana", C.Config())
        for _ in range(5):
            self.b.salvar_dados(d)
        self.assertIs(self.b.conn, conexao)

    def test_gravacao_e_rapida(self):
        d = self.b.entrar("Ana", C.Config())
        tempos = []
        for i in range(30):
            d.xp += 10
            t = time.perf_counter()
            self.b.salvar_dados(d)
            tempos.append((time.perf_counter() - t) * 1000)
        self.assertLess(sorted(tempos)[len(tempos) // 2], 200, "gravação mediana lenta demais")
        print(f"\n   [medição real] gravação no SQLite: mediana {sorted(tempos)[15]:.2f} ms, máx {max(tempos):.2f} ms")


class TestRecuperacao(Base):
    def test_arquivo_corrompido_e_movido_e_recriado(self):
        self.b.fechar()
        self.db.write_bytes(b"isto nao e um banco sqlite" * 50)
        self.b = B.Banco(self.db)
        self.assertEqual(self.b.listar_jogadores(), [])
        corrompidos = list(self.dir.glob("pythagora.corrompido-*.db"))
        self.assertEqual(len(corrompidos), 1)
        self.assertTrue(corrompidos[0].read_bytes().startswith(b"isto nao e"))
        self.b.entrar("Ana", C.Config())                          # o novo banco funciona

    def test_memoria_como_plano_b(self):
        m = B.Banco(":memory:")
        d = m.entrar("Ana", C.Config())
        d.xp = 10
        m.salvar_dados(d)
        self.assertEqual(m.carregar_dados().xp, 10)
        m.fechar()


class TestMigracao(Base):
    def json_antigo(self, **extra):
        dados = {"versao": 1, "config": {"qualidade": "baixa", "fps": 30, "teclado": "sempre",
                                         "tela_cheia": False, "tema": "escuro"},
                 "nome": "Ana", "historico": [[3, 5], [5, 5]], "xp": 240, "respondidas": 20, "acertos": 15}
        dados.update(extra)
        caminho = self.dir / "dados.json"
        caminho.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        return caminho

    def test_preserva_perfil_xp_historico_e_config(self):
        caminho = self.json_antigo()
        antes = sha(caminho)
        self.assertEqual(self.b.migrar_json(caminho), "migrado")
        r = self.b.carregar_dados()
        self.assertEqual((r.nome, r.xp, r.respondidas, r.acertos, r.incorretas), ("Ana", 240, 20, 15, 5))
        self.assertEqual(r.historico, [[3, 5], [5, 5]])
        self.assertEqual((r.config.tema, r.config.qualidade, r.config.fps, r.config.teclado),
                         ("escuro", "baixa", 30, "sempre"))
        self.assertEqual(sha(caminho), antes)                     # o JSON antigo NÃO foi tocado
        self.assertTrue(caminho.exists())

    def test_nao_duplica_ao_migrar_de_novo(self):
        caminho = self.json_antigo()
        self.assertEqual(self.b.migrar_json(caminho), "migrado")
        self.assertEqual(self.reabrir().migrar_json(caminho), "ja_migrado")
        self.assertEqual(self.b.migrar_json(caminho), "ja_migrado")
        self.assertEqual(len(self.b.listar_jogadores()), 1)
        self.assertEqual(self.b.conn.execute("SELECT COUNT(*) FROM quizzes").fetchone()[0], 2)

    def test_sem_arquivo(self):
        self.assertEqual(self.b.migrar_json(self.dir / "nao_existe.json"), "sem_arquivo")
        self.assertEqual(self.b.listar_jogadores(), [])

    def test_json_corrompido_nao_migra_e_nao_e_apagado(self):
        caminho = self.dir / "dados.json"
        caminho.write_text("{quebrado", encoding="utf-8")
        self.assertEqual(self.b.migrar_json(caminho), "falhou")
        self.assertTrue(caminho.exists())
        self.assertEqual(self.b.listar_jogadores(), [])

    def test_progresso_sem_nome_vira_estudante(self):
        caminho = self.json_antigo(nome="")
        self.assertEqual(self.b.migrar_json(caminho), "migrado")
        self.assertEqual(self.b.carregar_dados().nome, B.NOME_PADRAO)
        self.assertEqual(self.b.carregar_dados().xp, 240)

    def test_json_vazio_so_migra_configuracao(self):
        caminho = self.json_antigo(nome="", xp=0, respondidas=0, acertos=0, historico=[])
        self.assertEqual(self.b.migrar_json(caminho), "migrado")
        r = self.b.carregar_dados()
        self.assertEqual((r.nome, r.config.tema), ("", "escuro"))
        self.assertEqual(self.b.listar_jogadores(), [])

    def test_valores_invalidos_no_json_sao_saneados(self):
        caminho = self.json_antigo(xp=-50, acertos=999, historico=[[9, 3], "x", [2, 4]])
        self.assertEqual(self.b.migrar_json(caminho), "migrado")
        r = self.b.carregar_dados()
        self.assertEqual((r.xp, r.acertos, r.historico), (0, 20, [[2, 4]]))   # acertos limitado a respondidas

    def test_banco_que_ja_tem_jogadores_nao_e_misturado(self):
        self.b.criar_jogador("Zeca")
        self.assertEqual(self.b.migrar_json(self.json_antigo()), "ignorado")
        self.assertEqual([n for _, n, _, _ in self.b.listar_jogadores()], ["Zeca"])

    def test_banco_corrompido_e_remigrado_do_json(self):
        caminho = self.json_antigo()
        self.b.migrar_json(caminho)
        self.b.fechar()
        self.db.write_bytes(b"lixo" * 100)
        self.b = B.Banco(self.db)
        self.assertEqual(self.b.migrar_json(caminho), "migrado")     # recuperação a partir do JSON
        self.assertEqual(self.b.carregar_dados().xp, 240)

    def test_migracao_com_falha_e_desfeita(self):
        caminho = self.json_antigo()
        original = self.b._preencher
        def quebrar(*a, **k):
            r = original(*a, **k)
            r.xp += 1                                                # simula divergência na conferência
            return r
        self.b._preencher = quebrar
        self.assertEqual(self.b.migrar_json(caminho), "falhou")
        self.b._preencher = original
        self.assertEqual(self.b.listar_jogadores(), [])               # nada ficou pela metade
        self.assertIsNone(self.b._meta("json_migrado"))
        self.assertEqual(self.b.migrar_json(caminho), "migrado")      # pode tentar de novo


if __name__ == "__main__":
    unittest.main(verbosity=1)
