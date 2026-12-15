# -*- coding: utf-8 -*-
"""
Configurações e dados salvos do objeto de aprendizagem (SEM pygame: testável em qualquer lugar).

Guarda em um único arquivo JSON: preferências (qualidade, FPS, teclado na tela, tela cheia),
o nome do aluno e o histórico de quizzes. Valores inválidos ou arquivo corrompido nunca
derrubam o programa: o que não for válido volta ao padrão e o motivo vai para o log.
"""
import json
import logging
import os
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

import tema

LOG = logging.getLogger("pitagoras")

QUALIDADES = ("baixa", "media", "alta")
FPS_VALIDOS = (30, 60)
TECLADOS = ("auto", "sempre", "nunca")
LIMITE_HISTORICO = 200
LIMITE_CONTADOR = 10_000_000       # teto sensato para xp / respondidas / acertos
TAMANHO_MAX_NOME = 20

# Perfis de qualidade gráfica: o que cada um liga/desliga
PERFIS = {
    "baixa": dict(sombras=False, fade=False, fundo="solido", hover_anim=False),
    "media": dict(sombras=True, fade=True, fundo="degrade", hover_anim=True),
    "alta": dict(sombras=True, fade=True, fundo="decorado", hover_anim=True),
}


def eh_android():
    """True quando rodando empacotado pelo python-for-android (variáveis de ambiente
    definidas pelo bootstrap SDL2). PRECISA SER CONFIRMADO em um aparelho real."""
    return "ANDROID_ARGUMENT" in os.environ or "ANDROID_PRIVATE" in os.environ


@dataclass
class Config:
    qualidade: str = "alta"
    fps: int = 60
    teclado: str = "auto"
    tela_cheia: bool = False
    tema: str = tema.TEMA_PADRAO       # "claro" ou "escuro"

    @classmethod
    def padrao(cls, movel=False):
        """Em celulares o padrão é mais econômico (média qualidade, 30 FPS)."""
        return cls(qualidade="media", fps=30) if movel else cls()


@dataclass
class Dados:
    config: Config = field(default_factory=Config)
    nome: str = ""
    historico: list = field(default_factory=list)
    xp: int = 0                       # perfil do jogador
    respondidas: int = 0
    acertos: int = 0


def caminho_padrao():
    """Pasta privada do app no Android; em desktop, uma pasta oculta na home."""
    privada = os.environ.get("ANDROID_PRIVATE")
    pasta = Path(privada) if privada else Path.home() / ".pitagoras_trigonometria"
    return pasta / "dados.json"


def _valor_valido(chave: str, valor):
    if chave == "qualidade":
        return valor in QUALIDADES
    if chave == "fps":
        return isinstance(valor, int) and not isinstance(valor, bool) and valor in FPS_VALIDOS
    if chave == "teclado":
        return valor in TECLADOS
    if chave == "tela_cheia":
        return isinstance(valor, bool)
    if chave == "tema":
        return valor in tema.TEMAS
    return False


def _historico_valido(bruto):
    """Mantém só pares [acertos, total] coerentes (0 <= acertos <= total, total > 0)."""
    if not isinstance(bruto, list):
        return []
    limpo = []
    for item in bruto:
        if (isinstance(item, (list, tuple)) and len(item) == 2
                and all(isinstance(n, int) and not isinstance(n, bool) for n in item)
                and item[1] > 0 and 0 <= item[0] <= item[1]):
            limpo.append([item[0], item[1]])
    return limpo[-LIMITE_HISTORICO:]


def _contador_valido(valor):
    """Inteiro >= 0 (e não-booleano); qualquer outra coisa vira 0."""
    if isinstance(valor, int) and not isinstance(valor, bool) and valor >= 0:
        return min(valor, LIMITE_CONTADOR)
    return 0


def carregar(caminho: str | Path, movel = False):
    """Lê o arquivo de dados. Nunca levanta erro por arquivo ausente/corrompido."""
    padrao = Dados(Config.padrao(movel))
    try:
        texto = Path(caminho).read_text(encoding="utf-8")
    except FileNotFoundError:
        return padrao
    except OSError as erro:
        LOG.warning("Não foi possível ler %s: %s", caminho, erro)
        return padrao
    try:
        bruto = json.loads(texto)
    except json.JSONDecodeError as erro:
        LOG.warning("Arquivo de dados corrompido (%s): usando padrões.", erro)
        return padrao
    if not isinstance(bruto, dict):
        LOG.warning("Arquivo de dados em formato inesperado: usando padrões.")
        return padrao

    config = Config.padrao(movel)
    bruta = bruto.get("config")
    if isinstance(bruta, dict):
        for campo in fields(Config):
            if campo.name in bruta:
                if _valor_valido(campo.name, bruta[campo.name]):
                    setattr(config, campo.name, bruta[campo.name])
                else:
                    LOG.warning("Valor inválido para %s: %r (mantido o padrão).",
                                campo.name, bruta[campo.name])
    nome = bruto.get("nome")
    nome = nome.strip()[:TAMANHO_MAX_NOME] if isinstance(nome, str) else ""
    respondidas = _contador_valido(bruto.get("respondidas"))
    acertos = min(_contador_valido(bruto.get("acertos")), respondidas)   # nunca mais acertos que respostas
    return Dados(config, nome, _historico_valido(bruto.get("historico")),
                 _contador_valido(bruto.get("xp")), respondidas, acertos)


def salvar(dados, caminho: str | Path):
    """Grava de forma atômica (arquivo temporário + os.replace) para não corromper
    os dados se o app for fechado no meio da gravação. Levanta OSError se falhar."""
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conteudo = {
        "versao": 1,
        "config": asdict(dados.config),
        "nome": dados.nome,
        "historico": dados.historico[-LIMITE_HISTORICO:],
        "xp": dados.xp,
        "respondidas": dados.respondidas,
        "acertos": dados.acertos,
    }
    temporario = caminho.with_name(caminho.name + ".tmp")
    temporario.write_text(json.dumps(conteudo, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporario, caminho)
