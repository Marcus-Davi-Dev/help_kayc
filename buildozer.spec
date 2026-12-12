# Buildozer para Android. ATENÇÃO: este arquivo NÃO foi compilado nem testado em aparelho.
# Os valores marcados com (VERIFICAR) dependem das versões de Buildozer/python-for-android
# instaladas na sua máquina. Rode as checagens do README antes do primeiro build.
[app]
title = Pythagora
package.name = pitagorastrig
package.domain = br.edu.matematica
source.dir = .
source.include_exts = py,json
source.exclude_dirs = tests,baseline,bin,.buildozer,__pycache__
source.exclude_patterns = benchmark.py,*.pyw
version = 1.0.0

# (VERIFICAR) confirme se o seu p4a tem o recipe "pygame" com pygame 2.x e SDL2:
#   p4a recipes | grep -i pygame
requirements = python3,pygame

orientation = landscape
fullscreen = 1
# Nenhuma permissão necessária: os dados ficam na pasta privada do app (ANDROID_PRIVATE).
android.permissions =
android.archs = arm64-v8a
android.minapi = 24
# (VERIFICAR) use a API alvo exigida pela loja no momento da publicação.
android.api = 34
# Para a Play Store, gere AAB:
android.release_artifact = aab

# Ícone (VOCÊ PRECISA CRIAR): PNG 512x512 com o nome icone.png, depois descomente:
# icon.filename = %(source.dir)s/icone.png

# (VERIFICAR) bootstrap SDL2 é o usado por pygame 2.
p4a.bootstrap = sdl2

[buildozer]
log_level = 2
warn_on_root = 1
