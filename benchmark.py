# -*- coding: utf-8 -*-
"""
Benchmark de desenho: compara versões do app (ex.: a anterior x a nova) NO SEU computador.

    python benchmark.py baseline/app_pygame_anterior.py app_pygame.py

Mede, por tela: tempo médio, p95 e máximo de desenhar_quadro() (ms), além do tempo de
inicialização e do pico de memória Python (tracemalloc). Usa o driver de vídeo 'dummy'
(sem janela), portanto mede o custo de CPU do desenho, não o de GPU/monitor.
Os números dependem da máquina: rode os dois arquivos na MESMA máquina e compare.
"""
import importlib.util
import inspect
import os
import statistics
import sys
import tempfile
import time
import tracemalloc

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pygame  # noqa: E402  (o pygame REAL precisa estar instalado)

TELAS = ["menu", "teoria", "pitagoras", "trigonometria", "tabela", "ternas", "quiz", "historico"]
AQUECIMENTO, QUADROS = 40, 400


def carregar_modulo(caminho):
    spec = importlib.util.spec_from_file_location("app_" + str(abs(hash(caminho))), caminho)
    if spec is None:
        raise ModuleNotFoundError
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = modulo
    spec.loader.exec_module(modulo)
    return modulo


def medir(caminho):
    modulo = carregar_modulo(caminho)
    tracemalloc.start()
    t0 = time.perf_counter()
    pasta = tempfile.TemporaryDirectory()
    if "caminho_dados" in inspect.signature(modulo.App.__init__).parameters:
        app = modulo.App(caminho_dados=os.path.join(pasta.name, "dados.json"))
    else:
        app = modulo.App()
    inicializacao = (time.perf_counter() - t0) * 1000
    resultados = {}
    for chave in TELAS:
        app.ir(chave)
        if chave == "quiz":
            app.tela_atual.iniciar(3)
        tempos = []
        for i in range(AQUECIMENTO + QUADROS):
            t = time.perf_counter()
            app.desenhar_quadro()
            if i >= AQUECIMENTO:
                tempos.append((time.perf_counter() - t) * 1000)
        tempos.sort()
        resultados[chave] = (statistics.mean(tempos), tempos[int(len(tempos) * 0.95)], tempos[-1])
    pico = tracemalloc.get_traced_memory()[1] / 1e6
    tracemalloc.stop()
    pasta.cleanup()
    return inicializacao, resultados, pico


def main():
    caminhos = sys.argv[1:]
    if not caminhos:
        sys.exit(__doc__)
    saidas = {c: medir(c) for c in caminhos}
    print(f"pygame {pygame.version.ver} | Python {sys.version.split()[0]} | {QUADROS} quadros/tela\n")
    for c, (ini, res, pico) in saidas.items():
        print(f"== {c}\n   inicialização: {ini:.1f} ms | pico de memória Python: {pico:.1f} MB")
        print(f"   {'tela':<15}{'média ms':>10}{'p95 ms':>10}{'máx ms':>10}")
        for chave, (media, p95, maximo) in res.items():
            print(f"   {chave:<15}{media:>10.2f}{p95:>10.2f}{maximo:>10.2f}")
        print()


if __name__ == "__main__":
    main()
