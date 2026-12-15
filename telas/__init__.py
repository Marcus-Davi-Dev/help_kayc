# -*- coding: utf-8 -*-
from telas.base import Tela
from telas.nome import TelaNome
from telas.menu import TelaMenu
from telas.teoria import TelaTeoria
from telas.calculadora import TelaCalculadora
from telas.pitagoras import TelaPitagoras
from telas.trigonometria import TelaTrigonometria
from telas.tabela import TelaTabela
from telas.ternas import TelaTernas
from telas.quiz import TelaQuiz
from telas.historico import TelaHistorico
from telas.perfil import TelaPerfil
from telas.config import TelaConfig

__all__ = [
    'Tela', 'TelaNome', 'TelaMenu', 'TelaTeoria', 'TelaCalculadora',
    'TelaPitagoras', 'TelaTrigonometria', 'TelaTabela', 'TelaTernas',
    'TelaQuiz', 'TelaHistorico', 'TelaPerfil', 'TelaConfig',
]

TELAS = {
    'nome': TelaNome, 'menu': TelaMenu, 'teoria': TelaTeoria,
    'pitagoras': TelaPitagoras, 'trigonometria': TelaTrigonometria,
    'tabela': TelaTabela, 'ternas': TelaTernas, 'quiz': TelaQuiz,
    'historico': TelaHistorico,
    'configuracao': TelaConfig,
    'perfil': TelaPerfil,
}

DICAS = {
    'nome':          'Digite seu nome e aperte ENTER ou clique em Continuar.',
    'menu':          'Clique em uma atividade ou aperte 1 a 7 (0 para sair) no teclado.',
    'teoria':        'Navegue pelas abas para revisar as fórmulas e exemplos.',
    'pitagoras':     'Digite dois lados conhecidos e aperte ENTER (ou Calcular).',
    'trigonometria': 'Informe o ângulo e um lado para descobrir os outros dois.',
    'tabela':        'Consulte os valores exatos e decimais dos ângulos notáveis.',
    'ternas':        'Mude o limite e explore os triângulos perfeitos.',
    'quiz':          'Responda cada questão. Ao final, seu desempenho é salvo.',
    'historico':     'Acompanhe sua evolução nas tentativas anteriores.',
    'configuracao':  'Escolha o tema, a qualidade visual ou apague os dados salvos.',
    'perfil':        'Veja seu XP, nível e estatísticas de desempenho.',
}