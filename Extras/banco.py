# -*- coding: utf-8 -*-
"""
Banco de dados local do Pythagora (SQLite, biblioteca padrão sqlite3). SEM pygame: testável sozinho.

Tabelas
  meta            versão do esquema, jogador atual e marca de "JSON já migrado"
  jogadores       id, nome (único, sem diferenciar maiúsculas), criado_em, ultima_sessao
  progresso       xp, nivel, respondidas, corretas, incorretas, sequências (1 linha por jogador)
  configuracoes   tema, qualidade, fps, teclado, tela cheia (chave -> valor em JSON)
  quizzes         histórico: cada quiz concluído (acertos, total, data) de cada jogador
  aprendizagem    respondidas/corretas por dificuldade (Fácil, Médio, Difícil) de cada jogador

Regras de segurança
  * toda consulta usa parâmetros "?" (nunca texto concatenado) -> sem SQL injection
  * cada gravação é UMA transação (tudo ou nada); erro = rollback automático
  * uma única conexão fica aberta durante o jogo (não abre/fecha a cada gravação)
  * arquivo corrompido é movido para o lado e um banco novo é criado (o JSON antigo, se existir,
    é migrado de novo); o JSON antigo NUNCA é apagado nem alterado
"""
import json
import logging
import sqlite3
import time
from dataclasses import fields
from datetime import datetime
from pathlib import Path

import configuracao
import progresso
from configuracao import Config, Dados

LOG = configuracao.LOG
VERSAO_ESQUEMA = 1
NOME_ARQUIVO = "pythagora.db"
NOME_PADRAO = "Estudante"

ESQUEMA = """
CREATE TABLE IF NOT EXISTS meta (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS jogadores (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    nome          TEXT NOT NULL UNIQUE COLLATE NOCASE,
    criado_em     TEXT NOT NULL,
    ultima_sessao TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS progresso (
    jogador_id      INTEGER PRIMARY KEY REFERENCES jogadores(id) ON DELETE CASCADE,
    xp              INTEGER NOT NULL DEFAULT 0 CHECK (xp >= 0),
    nivel           INTEGER NOT NULL DEFAULT 1 CHECK (nivel >= 1),
    respondidas     INTEGER NOT NULL DEFAULT 0 CHECK (respondidas >= 0),
    corretas        INTEGER NOT NULL DEFAULT 0 CHECK (corretas >= 0),
    incorretas      INTEGER NOT NULL DEFAULT 0 CHECK (incorretas >= 0),
    sequencia_atual INTEGER NOT NULL DEFAULT 0 CHECK (sequencia_atual >= 0),
    maior_sequencia INTEGER NOT NULL DEFAULT 0 CHECK (maior_sequencia >= 0)
);
CREATE TABLE IF NOT EXISTS configuracoes (
    chave TEXT PRIMARY KEY,
    valor TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS quizzes (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    jogador_id   INTEGER NOT NULL REFERENCES jogadores(id) ON DELETE CASCADE,
    acertos      INTEGER NOT NULL,
    total        INTEGER NOT NULL CHECK (total > 0),
    realizado_em TEXT NOT NULL,
    CHECK (acertos BETWEEN 0 AND total)
);
CREATE INDEX IF NOT EXISTS idx_quizzes_jogador ON quizzes(jogador_id, id);
CREATE TABLE IF NOT EXISTS aprendizagem (
    jogador_id  INTEGER NOT NULL REFERENCES jogadores(id) ON DELETE CASCADE,
    dificuldade TEXT NOT NULL,
    respondidas INTEGER NOT NULL DEFAULT 0 CHECK (respondidas >= 0),
    corretas    INTEGER NOT NULL DEFAULT 0 CHECK (corretas >= 0),
    PRIMARY KEY (jogador_id, dificuldade)
);
"""


def agora_iso():
    """Data e hora atuais em texto (ex.: 2026-12-05T14:30:00)."""
    return datetime.now().isoformat(timespec="seconds")


def caminho_do_banco(caminho_json):
    """O banco fica na mesma pasta do antigo dados.json."""
    return Path(caminho_json).with_name(NOME_ARQUIVO)


class Banco:
    """Acesso ao SQLite. Crie UM objeto por execução do jogo e feche com fechar() ao sair."""

    def __init__(self, caminho):
        self.caminho = Path(caminho)
        self.em_memoria = str(caminho) == ":memory:"
        if not self.em_memoria:
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
        self.conn = self._abrir()

    # ------------------------------------------------------------ abertura e recuperação
    def _conectar(self):
        conn = sqlite3.connect(str(self.caminho))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")          # ativa os relacionamentos (cascata etc.)
        return conn

    def _abrir(self):
        conn = None
        try:
            conn = self._conectar()
            veredito = conn.execute("PRAGMA quick_check").fetchone()[0]
            if veredito != "ok":
                raise sqlite3.DatabaseError(f"quick_check: {veredito}")
            self._criar_esquema(conn)
            return conn
        except sqlite3.DatabaseError as erro:
            if conn is not None:
                conn.close()
            if self.em_memoria or not self.caminho.exists():
                raise
            destino = self.caminho.with_name(
                f"{self.caminho.stem}.corrompido-{int(time.time())}{self.caminho.suffix}")
            LOG.warning("Banco ilegível (%s). Movendo para %s e criando um novo.", erro, destino)
            self.caminho.replace(destino)
            conn = self._conectar()
            self._criar_esquema(conn)
            return conn

    @staticmethod
    def _criar_esquema(conn):
        with conn:                                       # transação
            conn.executescript(ESQUEMA)
            conn.execute("INSERT OR IGNORE INTO meta(chave, valor) VALUES ('versao_esquema', ?)",
                         (str(VERSAO_ESQUEMA),))

    def fechar(self):
        try:
            self.conn.close()
        except sqlite3.Error as erro:
            LOG.warning("Erro ao fechar o banco: %s", erro)

    # ------------------------------------------------------------ meta
    def _meta(self, chave):
        linha = self.conn.execute("SELECT valor FROM meta WHERE chave = ?", (chave,)).fetchone()
        return linha["valor"] if linha else None

    def _definir_meta(self, chave, valor):
        self.conn.execute("INSERT OR REPLACE INTO meta(chave, valor) VALUES (?, ?)", (chave, str(valor)))

    # ------------------------------------------------------------ jogadores (criar, consultar, atualizar, excluir)
    def listar_jogadores(self):
        """Lista de (id, nome, xp, nivel), do mais recente para o mais antigo."""
        linhas = self.conn.execute(
            "SELECT j.id, j.nome, p.xp, p.nivel FROM jogadores j "
            "JOIN progresso p ON p.jogador_id = j.id ORDER BY j.ultima_sessao DESC, j.id DESC").fetchall()
        return [(l["id"], l["nome"], l["xp"], l["nivel"]) for l in linhas]

    def buscar_id(self, nome):
        """Id do jogador com esse nome (ignora maiúsculas/minúsculas) ou None."""
        linha = self.conn.execute("SELECT id FROM jogadores WHERE nome = ?", (nome,)).fetchone()
        return linha["id"] if linha else None

    def nome_em_uso(self, nome, exceto_id=0):
        linha = self.conn.execute("SELECT id FROM jogadores WHERE nome = ? AND id <> ?",
                                  (nome, exceto_id)).fetchone()
        return linha is not None

    def _criar_jogador(self, nome):
        agora = agora_iso()
        cursor = self.conn.execute(
            "INSERT INTO jogadores(nome, criado_em, ultima_sessao) VALUES (?, ?, ?)", (nome, agora, agora))
        jid = cursor.lastrowid
        self.conn.execute("INSERT INTO progresso(jogador_id) VALUES (?)", (jid,))
        return jid

    def criar_jogador(self, nome):
        """Cria o jogador (e a linha de progresso) numa transação e devolve o id."""
        with self.conn:
            return self._criar_jogador(nome)

    def renomear_jogador(self, jogador_id, novo_nome):
        """True se renomeou; False se já existe outro jogador com esse nome."""
        try:
            with self.conn:
                self.conn.execute("UPDATE jogadores SET nome = ? WHERE id = ?", (novo_nome, jogador_id))
            return True
        except sqlite3.IntegrityError:
            return False

    def excluir_jogador(self, jogador_id):
        """Apaga o jogador e, em cascata, progresso, histórico e aprendizagem dele."""
        with self.conn:
            self.conn.execute("DELETE FROM jogadores WHERE id = ?", (jogador_id,))
            if self._meta("jogador_atual") == str(jogador_id):
                self.conn.execute("DELETE FROM meta WHERE chave = 'jogador_atual'")

    def jogador_atual_id(self):
        texto = self._meta("jogador_atual")
        if texto is None or not texto.isdigit():
            return None
        existe = self.conn.execute("SELECT 1 FROM jogadores WHERE id = ?", (int(texto),)).fetchone()
        return int(texto) if existe else None

    # ------------------------------------------------------------ configurações
    def carregar_config(self, movel=False):
        """Lê as preferências; valor ausente ou inválido volta ao padrão."""
        config = Config.padrao(movel)
        nomes = {c.name for c in fields(Config)}
        for linha in self.conn.execute("SELECT chave, valor FROM configuracoes"):
            if linha["chave"] not in nomes:
                continue
            try:
                valor = json.loads(linha["valor"])
            except json.JSONDecodeError:
                continue
            if configuracao._valor_valido(linha["chave"], valor):
                setattr(config, linha["chave"], valor)
            else:
                LOG.warning("Configuração inválida no banco: %s=%r (mantido o padrão).", linha["chave"], valor)
        return config

    def _salvar_config(self, config):
        for campo in fields(Config):
            self.conn.execute("INSERT OR REPLACE INTO configuracoes(chave, valor) VALUES (?, ?)",
                              (campo.name, json.dumps(getattr(config, campo.name))))

    # ------------------------------------------------------------ carregar
    def _preencher(self, dados, jogador_id):
        """Copia do banco para o objeto Dados: perfil, progresso, histórico e aprendizagem."""
        jog = self.conn.execute("SELECT * FROM jogadores WHERE id = ?", (jogador_id,)).fetchone()
        prog = self.conn.execute("SELECT * FROM progresso WHERE jogador_id = ?", (jogador_id,)).fetchone()
        dados.jogador_id = jogador_id
        dados.nome = jog["nome"]
        dados.criado_em = jog["criado_em"]
        dados.ultima_sessao = jog["ultima_sessao"]
        dados.xp = prog["xp"]
        dados.respondidas = prog["respondidas"]
        dados.acertos = prog["corretas"]
        dados.sequencia_atual = prog["sequencia_atual"]
        dados.maior_sequencia = prog["maior_sequencia"]
        recentes = self.conn.execute(
            "SELECT acertos, total FROM quizzes WHERE jogador_id = ? ORDER BY id DESC LIMIT ?",
            (jogador_id, configuracao.LIMITE_HISTORICO)).fetchall()
        dados.historico = [[l["acertos"], l["total"]] for l in reversed(recentes)]
        dados.historico_gravado = len(dados.historico)
        dados.aprendizagem = {l["dificuldade"]: [l["respondidas"], l["corretas"]] for l in self.conn.execute(
            "SELECT dificuldade, respondidas, corretas FROM aprendizagem WHERE jogador_id = ?", (jogador_id,))}
        return dados

    def carregar_dados(self, movel=False):
        """Dados do jogador atual (ou vazios, se ninguém entrou ainda) + configurações."""
        dados = Dados(config=self.carregar_config(movel))
        jid = self.jogador_atual_id()
        if jid is not None:
            self._preencher(dados, jid)
        return dados

    def entrar(self, nome, config):
        """Login: usa o jogador com esse nome ou cria um novo, e o torna o jogador atual."""
        with self.conn:
            jid = self.buscar_id(nome)
            if jid is None:
                jid = self._criar_jogador(nome)
            self.conn.execute("UPDATE jogadores SET ultima_sessao = ? WHERE id = ?", (agora_iso(), jid))
            self._definir_meta("jogador_atual", jid)
        return self._preencher(Dados(config=config), jid)

    # ------------------------------------------------------------ salvar (uma transação)
    def salvar_dados(self, dados):
        """Grava configurações e o jogador atual. Tudo ou nada: erro no meio desfaz tudo."""
        with self.conn:
            self._salvar_config(dados.config)
            if not dados.nome:
                if not (dados.xp or dados.respondidas or dados.historico):
                    return                                  # ninguém entrou ainda: só as preferências
                dados.nome = NOME_PADRAO                    # nunca descarta progresso: usa o jogador padrão
            if not dados.jogador_id or self.conn.execute(
                    "SELECT 1 FROM jogadores WHERE id = ?", (dados.jogador_id,)).fetchone() is None:
                existente = self.buscar_id(dados.nome)
                dados.jogador_id = existente if existente is not None else self._criar_jogador(dados.nome)
            jid = dados.jogador_id
            self._definir_meta("jogador_atual", jid)         # quem está sendo salvo é o jogador atual
            try:                                            # nome mudou? (renomear pelo perfil)
                self.conn.execute("UPDATE jogadores SET nome = ?, ultima_sessao = ? WHERE id = ?",
                                  (dados.nome, agora_iso(), jid))
            except sqlite3.IntegrityError:
                LOG.warning("Já existe outro jogador chamado %r; mantendo o nome anterior.", dados.nome)
                dados.nome = self.conn.execute("SELECT nome FROM jogadores WHERE id = ?", (jid,)).fetchone()["nome"]
            self.conn.execute(
                "INSERT OR REPLACE INTO progresso(jogador_id, xp, nivel, respondidas, corretas, incorretas, "
                "sequencia_atual, maior_sequencia) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (jid, dados.xp, progresso.nivel_do_xp(dados.xp), dados.respondidas, dados.acertos,
                 dados.incorretas, dados.sequencia_atual, dados.maior_sequencia))
            self._salvar_historico(dados, jid)
            for dificuldade, (resp, corr) in dados.aprendizagem.items():
                self.conn.execute(
                    "INSERT OR REPLACE INTO aprendizagem(jogador_id, dificuldade, respondidas, corretas) "
                    "VALUES (?, ?, ?, ?)", (jid, dificuldade, resp, corr))

    def _salvar_historico(self, dados, jid):
        """O histórico só cresce: grava apenas as linhas novas (as já gravadas não se repetem)."""
        if dados.historico_gravado > len(dados.historico):  # a lista foi esvaziada por fora: refaz
            self.conn.execute("DELETE FROM quizzes WHERE jogador_id = ?", (jid,))
            dados.historico_gravado = 0
        agora = agora_iso()
        for acertos, total in dados.historico[dados.historico_gravado:]:
            self.conn.execute(
                "INSERT INTO quizzes(jogador_id, acertos, total, realizado_em) VALUES (?, ?, ?, ?)",
                (jid, acertos, total, agora))
        dados.historico_gravado = len(dados.historico)

    def apagar_historico(self, dados):
        """Zera o histórico de quizzes do jogador (XP e nível continuam)."""
        with self.conn:
            if dados.jogador_id:
                self.conn.execute("DELETE FROM quizzes WHERE jogador_id = ?", (dados.jogador_id,))
        dados.historico.clear()
        dados.historico_gravado = 0

    # ------------------------------------------------------------ migração do JSON antigo
    def migrar_json(self, caminho_json, movel=False):
        """Importa o dados.json antigo UMA vez. Retorna 'sem_arquivo', 'ja_migrado', 'ignorado',
        'migrado' ou 'falhou'. O arquivo antigo não é apagado nem alterado."""
        caminho = Path(caminho_json)
        if self._meta("json_migrado") is not None:
            return "ja_migrado"
        if not caminho.exists():
            return "sem_arquivo"
        try:
            json.loads(caminho.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as erro:
            LOG.warning("Não foi possível migrar %s (%s); o arquivo foi mantido.", caminho, erro)
            return "falhou"
        antigo = configuracao.carregar(caminho, movel)      # já validado campo a campo
        if self.conn.execute("SELECT COUNT(*) FROM jogadores").fetchone()[0] > 0:
            with self.conn:
                self._definir_meta("json_migrado", "ignorado")   # o banco já tem jogadores: não mistura
            return "ignorado"
        tem_progresso = bool(antigo.xp or antigo.respondidas or antigo.historico)
        nome = antigo.nome.strip() or (NOME_PADRAO if tem_progresso else "")
        try:
            with self.conn:
                self._salvar_config(antigo.config)
                if nome:
                    jid = self._criar_jogador(nome)
                    antigo.jogador_id = jid
                    antigo.nome = nome
                    antigo.historico_gravado = 0
                    self.conn.execute(
                        "UPDATE progresso SET xp=?, nivel=?, respondidas=?, corretas=?, incorretas=? "
                        "WHERE jogador_id=?", (antigo.xp, progresso.nivel_do_xp(antigo.xp), antigo.respondidas,
                                               antigo.acertos, antigo.incorretas, jid))
                    self._salvar_historico(antigo, jid)
                    self._definir_meta("jogador_atual", jid)
                    conferido = self._preencher(Dados(config=antigo.config), jid)    # CONFERE antes de confirmar
                    if (conferido.xp, conferido.respondidas, conferido.acertos) != (
                            antigo.xp, antigo.respondidas, antigo.acertos) or \
                            conferido.historico != [list(h) for h in antigo.historico][-configuracao.LIMITE_HISTORICO:]:
                        raise sqlite3.IntegrityError("conferência da migração falhou")
                self._definir_meta("json_migrado", agora_iso())
        except sqlite3.Error as erro:
            LOG.warning("Migração do JSON desfeita (%s); o arquivo antigo foi mantido.", erro)
            return "falhou"
        LOG.info("Dados do JSON antigo migrados para o SQLite (%s).", caminho)
        return "migrado"
