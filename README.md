# Pythagora (pygame)

Objeto de aprendizagem de Matemática (8º/9º anos): teoria, calculadoras de Pitágoras e
trigonometria, ângulos notáveis, ternas pitagóricas e quiz — agora com configurações salvas,
teclado numérico na tela (toque) e laço que descansa quando nada muda.

## Estrutura
| Arquivo | Papel |
|---|---|
| `logica.py` | Matemática, banco de questões e utilitários numéricos (sem pygame, testável) |
| `configuracao.py` | Configurações, nome e histórico salvos em JSON (sem pygame, testável) |
| `tema.py` | Paletas clara/escura, cores fixas da identidade e verificação de contraste (sem pygame) |
| `progresso.py` | Regras de XP e níveis (sem pygame, testável) |
| `app_pygame.py` | Interface: componentes, telas (incl. Perfil), teclado na tela e laço principal |
| `main.py` / `*.pyw` | Pontos de entrada (desktop / Android / Windows sem console) |
| `tests/` | 147 testes (lógica, configuração, XP/níveis, perfil, tema, geometria, interface) + `fake_pygame` p/ rodar sem pygame |
| `benchmark.py` | Mede tempo de desenho e memória; compara duas versões |
| `baseline/` | Versões anteriores (`app_pygame_anterior.py`, `app_pygame_antes_do_perfil.py`, `app_pygame_antes_do_tema.py`) para comparar no benchmark |
| `buildozer.spec` | Configuração Android (**não compilada**) |

## Perfil, XP e níveis
- **Menu:** o cartão "Perfil" (canto inferior direito) mostra nome, nível e barra de XP; clique nele,
  aperte `P` ou clique na etiqueta do jogador no cabeçalho (qualquer tela) para abrir a tela de perfil.
  As 8 opções originais do menu continuam iguais.
- **Perfil:** nome/apelido editável (ENTER ou "Salvar"), nível, título, barra de XP, questões respondidas,
  acertos, taxa de acerto e quizzes concluídos.
- **XP (só no quiz):** Fácil +10, Médio +20, Difícil +30; acertar na 2ª tentativa vale metade; errar não
  tira nem dá XP. Cada questão conta **uma única vez** (barreiras em `TelaQuiz.responder` e
  `concluir_questao`). Custo do nível n → n+1 = 50 + 25·(n−1). As regras ficam em `progresso.py`.
- **Salvamento:** nome, XP e contadores vão para o mesmo `dados.json` das configurações. Após uma resposta,
  a gravação é adiada ~1,5 s (várias respostas = 1 escrita); também grava ao fim do quiz, ao trocar o nome,
  ao perder o foco e ao sair. Nunca grava durante o desenho dos quadros.
- **Animações:** botões (hover/clique), transição entre telas (a tela anterior se dissolve), entrada dos
  cartões do menu, barra de XP que preenche suavemente, "+XP" flutuante, balanço do campo ao errar, anel e
  mensagem de feedback do acerto, banner com partículas ao subir de nível. Todas usam o tempo real (dt), não
  bloqueiam o teclado/mouse e o laço volta a descansar quando terminam. Na qualidade **Baixa** ficam
  desligadas (sem partículas, sem transição, barra de XP instantânea).

## Tema claro/escuro e identidade
- **Tema:** botão com ícone e rótulo ("Claro"/"Escuro") no cabeçalho de todas as telas, e linha "Tema" em
  Configurações. A troca é imediata (a tela atual não é reiniciada, então nada digitado se perde) e fica
  salva em `dados.json`. Padrão: claro (mantém o visual anterior).
- **Sistema de cores:** todas as cores vêm de `tema.py`. O código de interface usa *nomes* ("painel",
  "azul", "texto"…); widgets e mensagens que guardam cor guardam o nome, não o RGB, por isso acompanham a troca.
  Há teste que falha se aparecer um RGB digitado à mão em `app_pygame.py`.
- **Contraste:** cada par texto/fundo importante é verificado por razão de contraste WCAG nos dois temas
  (4,5 para texto normal; 3 para texto grande/botões). O tema escuro parte da imagem de referência
  (`#111827`, azul `#60A5FA`, âmbar `#FBBF24`, lema `#93C5FD`).
- **Identidade:** nome oficial **Pythagora**. Logotipo desenhado em código (triângulo retângulo com marcador do
  ângulo reto e a² em âmbar), usado na tela inicial e no cabeçalho; título da janela, legenda do cabeçalho,
  título do menu e créditos em Configurações usam o nome. Nenhuma imagem externa.
- **Botões:** padronizados em altura (48 px), espaçamento (16 px) e hierarquia — ação principal preenchida
  (azul); ações secundárias de contorno; ação destrutiva em vermelho. Grupos centralizados por
  `grupo_centralizado()`. Estados: normal, hover, pressionado e desabilitado.

## Desktop
```
pip install pygame
python main.py            # ou dois cliques em pitagoras_trigonometria_pygame.pyw (Windows)
```
Atalhos: `ESC` menu · `F11` tela cheia · `C` configurações (no menu) · `TAB`/`ENTER` nas calculadoras.
Dados salvos em `~/.pitagoras_trigonometria/dados.json` (caminho exibido em Configurações).

## Testes
```
python -m unittest discover -s tests -t .
```
Usa o pygame real (driver `dummy`) se instalado; senão, o simulador de `tests/fake_pygame`
(que não desenha: só exercita lógica e eventos).

## Benchmark (rode na SUA máquina, com pygame real)
```
python benchmark.py baseline/app_pygame_anterior.py app_pygame.py
```
Compare as duas saídas na mesma máquina. Nenhum número foi medido ainda.

## Android (NÃO testado)
Requer Linux ou WSL2, Python 3, JDK 17, Android SDK/NDK (o Buildozer baixa).
```
pip install buildozer cython
sudo apt install -y git zip unzip openjdk-17-jdk autoconf libtool pkg-config zlib1g-dev \
    libncurses5-dev libncursesw5-dev libtinfo5 cmake libffi-dev libssl-dev
buildozer android recipes | grep -i pygame      # confirme que há recipe pygame
buildozer -v android debug                       # gera bin/*.apk
adb install -r bin/*.apk                         # instala no aparelho (depuração USB)
buildozer android release                        # AAB (precisa de keystore: veja docs do Buildozer)
```
Checklist obrigatório no aparelho: abre sem travar; toque nos botões; teclado numérico aparece
ao tocar num campo; teclado do sistema no campo de nome; salvar/recarregar dados
(`ANDROID_PRIVATE`); pausar/retomar o app; girar/redimensionar; consumo de bateria.
iOS **não** foi avaliado (pygame não tem caminho de empacotamento direto; exigiria migração).
