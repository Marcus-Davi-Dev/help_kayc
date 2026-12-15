# -*- coding: utf-8 -*-
"""
Lógica matemática do objeto de aprendizagem (SEM pygame: testável em qualquer lugar).

Teorema de Pitágoras, razões trigonométricas, ternas pitagóricas, ângulos notáveis,
banco de questões do quiz e utilitários de texto numérico. É o mesmo código do programa
original em console, apenas movido para este módulo.
"""
import math


def formatar_numero(valor: float, casas=2):
    """[5] [3] Converte número em texto no padrão brasileiro (vírgula decimal)."""
    texto = f"{valor:.{casas}f}"
    return texto.replace(".", ",")


def ler_positivo(txt: str, rotulo: str):
    """[5] [1] [3] Converte o texto de um campo em número positivo.
    Retorna (valor, None) se der certo ou (None, mensagem_de_erro)."""
    t = txt.strip().replace(",", ".")            # [3] aceita vírgula decimal
    if t == "":
        return None, f'Preencha o campo "{rotulo}".'
    try:
        valor = float(t)
    except ValueError:
        return None, "Digite apenas números (ex.: 3 ou 4,5)."
    if not math.isfinite(valor):
        return None, "Digite apenas números (ex.: 3 ou 4,5)."
    if valor <= 0:                               # [1]
        return None, "O valor precisa ser maior que zero."
    return valor, None


def calcular_hipotenusa(cateto_a: float, cateto_b: float):
    """[5] Teorema de Pitágoras: a² = b² + c²  ->  a = √(b² + c²)."""
    return math.sqrt(cateto_a ** 2 + cateto_b ** 2)


def calcular_cateto(hipotenusa: float, cateto_conhecido: float):
    """[5] [1] Descobre o cateto que falta: c = √(a² − b²).
    Retorna None quando o triângulo é impossível."""
    if hipotenusa <= 0 or cateto_conhecido <= 0 or hipotenusa <= cateto_conhecido:
        return None
    return math.sqrt(hipotenusa ** 2 - cateto_conhecido ** 2)


def eh_triangulo_retangulo(lado1: float, lado2: float, lado3: float):
    """[5] [4] [1] Verifica se três lados formam um triângulo retângulo."""
    if lado1 <= 0 or lado2 <= 0 or lado3 <= 0:
        return False
    lados = sorted([lado1, lado2, lado3])        # [4] lista ordenada
    menor, medio, maior = lados
    return math.isclose(menor ** 2 + medio ** 2, maior ** 2, rel_tol=1e-9)


def calcular_razoes(cateto_oposto: float, cateto_adjacente: float):
    """[5] Hipotenusa, seno, cosseno, tangente e ângulo (em graus)."""
    if cateto_oposto <= 0 or cateto_adjacente <= 0:
        raise ValueError("Os catetos precisam ser maiores que zero.")
    hipotenusa = calcular_hipotenusa(cateto_oposto, cateto_adjacente)
    return {
        "hipotenusa": hipotenusa,
        "seno": cateto_oposto / hipotenusa,
        "cosseno": cateto_adjacente / hipotenusa,
        "tangente": cateto_oposto / cateto_adjacente,
        "angulo": math.degrees(math.atan(cateto_oposto / cateto_adjacente)),
    }


def lados_por_angulo(angulo_graus: float, hipotenusa: float):
    """[5] oposto = h·sen(θ)  e  adjacente = h·cos(θ)."""
    radianos = math.radians(angulo_graus)
    oposto = hipotenusa * math.sin(radianos)
    adjacente = hipotenusa * math.cos(radianos)
    return oposto, adjacente


def gerar_ternas_pitagoricas(limite: int):
    """[5] [2] [4] Gera ternas pitagóricas (a, b, c) com c <= limite (matriz)."""
    ternas = []
    for a in range(1, limite + 1):
        for b in range(a, limite + 1):
            c = math.isqrt(a * a + b * b)
            if c > limite:
                break
            if c * c == a * a + b * b:
                ternas.append([a, b, c])
    return ternas


def tabela_angulos_notaveis():
    """[5] [4] [2] Matriz [ângulo, seno, cosseno, tangente] de 30°, 45° e 60°."""
    matriz = []
    for angulo in [30, 45, 60]:
        rad = math.radians(angulo)
        matriz.append([angulo, math.sin(rad), math.cos(rad), math.tan(rad)])
    return matriz


def classificar_desempenho(acertos: int, total: int):
    """[5] [1] Devolve (mensagem, nível) conforme o percentual de acertos."""
    if total <= 0:
        return "Vamos estudar mais um pouco? Releia a teoria.", "baixo"
    percentual = acertos / total * 100
    if percentual == 100:
        return "Excelente! Você dominou o conteúdo!", "otimo"
    elif percentual >= 70:
        return "Muito bom! Falta pouco para a perfeição.", "bom"
    elif percentual >= 50:
        return "Bom começo! Revise a teoria e tente de novo.", "regular"
    else:
        return "Vamos estudar mais um pouco? Releia a teoria.", "baixo"


# [4] MATRIZ: BANCO DE QUESTÕES DO QUIZ
# Cada linha = [enunciado, resposta numérica, dica, nível]
BANCO_QUESTOES = [
    ["Catetos 3 e 4. Quanto mede a hipotenusa?", 5,
     "Some os quadrados dos catetos e tire a raiz: 9 + 16 = 25.", "Fácil"],
    ["Catetos 6 e 8. Quanto mede a hipotenusa?", 10,
     "36 + 64 = 100. Qual número ao quadrado dá 100?", "Fácil"],
    ["Hipotenusa 13 e um cateto 5. Quanto mede o outro cateto?", 12,
     "Agora subtraia: 169 − 25 = 144.", "Médio"],
    ["Hipotenusa 10 e um cateto 6. Quanto mede o outro cateto?", 8,
     "100 − 36 = 64.", "Médio"],
    ["Num triângulo retângulo, sen(30°) vale quanto? (use decimal)", 0.5,
     "Veja a tabela de ângulos notáveis no menu.", "Médio"],
    ["Num triângulo retângulo, cos(60°) vale quanto? (use decimal)", 0.5,
     "Seno de um ângulo = cosseno do complemento.", "Médio"],
    ["Hipotenusa 20 e ângulo de 30°. Quanto mede o cateto oposto?", 10,
     "oposto = hipotenusa × sen(30°) = 20 × 0,5.", "Difícil"],
    ["Cateto oposto 7 e cateto adjacente 7. Quanto vale a tangente?", 1,
     "tangente = oposto ÷ adjacente.", "Fácil"],
]