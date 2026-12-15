#!/bin/sh
#
# install.sh — instala a Fuji sem precisar de Python (Linux e macOS).
#
# Baixa o pacote da Fuji da página de releases do GitHub, confere o SHA-256,
# extrai em ~/.local/share/fuji e cria o comando em ~/.local/bin/fuji.
# Rodar de novo atualiza.
#
# Uso (uma linha, no terminal):
#     curl -fsSL https://raw.githubusercontent.com/NovaDev27/fuji/master/install.sh | sh
#
# Opções, por variável de ambiente:
#     FUJI_VERSAO=v0.3.0      instala essa versão (padrão: a última estável;
#                             se ainda não houver estável, a pré-release mais nova)
#     FUJI_DESTINO=/caminho   instala em outra pasta (o comando vai para FUJI_BIN)
#     FUJI_BIN=/caminho       pasta do comando fuji (padrão: ~/.local/bin)
#     FUJI_SEM_PATH=1         não mexe no arquivo de configuração do shell
#     FUJI_DESINSTALAR=1      remove a Fuji e o comando
#
#     curl -fsSL .../install.sh | FUJI_VERSAO=v0.3.0 sh
#
# Quem mexe no código da Fuji (com Python): use o install-dev.sh.

set -eu

REPO="NovaDev27/fuji"
DESTINO="${FUJI_DESTINO:-$HOME/.local/share/fuji}"
BIN="${FUJI_BIN:-$HOME/.local/bin}"
PASTA="$DESTINO/fuji"                 # o pacote traz a pasta fuji/ com o executável fuji dentro
MARCA="# adicionado pelo instalador da Fuji"

erro() {
    echo "" >&2
    echo "╔══ ERRO FUJI ══════════════════════════════" >&2
    for linha in "$@"; do echo "║  $linha" >&2; done
    echo "╚═══════════════════════════════════════════" >&2
    exit 1
}

baixador() {   # escreve "curl" ou "wget"
    # O curl instalado pelo snap (o Ubuntu sugere "sudo snap install curl"
    # quando falta o curl) roda isolado e não consegue gravar na pasta
    # temporária. Nesse caso vai o wget, como fazem os instaladores da uv e
    # do starship.
    if command -v curl >/dev/null 2>&1; then
        case "$(command -v curl)" in
            /snap/*) ;;
            *) echo curl; return ;;
        esac
    fi
    if command -v wget >/dev/null 2>&1; then echo wget; return; fi
    case "$(command -v curl 2>/dev/null || true)" in
        /snap/*) erro "O curl instalado pelo snap não consegue gravar a Fuji." \
                      "Troque pelo curl do sistema e rode de novo:" \
                      "  sudo snap remove curl && sudo apt install curl" ;;
    esac
    erro "Precisa do curl ou do wget para baixar a Fuji." \
         "No Debian/Ubuntu/Raspberry Pi OS: sudo apt install curl"
}

baixar() {   # baixar URL ARQUIVO   (ARQUIVO "-" = saída padrão)
    if [ "$BAIXADOR" = curl ]; then
        curl -fsSL --retry 3 -o "$2" "$1"
    else
        wget -q -O "$2" "$1"
    fi
}

sha256() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | cut -d' ' -f1
    elif command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$1" | cut -d' ' -f1
    else
        erro "Não achei sha256sum nem shasum para conferir o download."
    fi
}

arquivo_do_shell() {
    case "$(basename "${SHELL:-sh}")" in
        zsh)  echo "$HOME/.zshrc" ;;
        bash) if [ "$(uname -s)" = "Darwin" ]; then echo "$HOME/.bash_profile"; else echo "$HOME/.bashrc"; fi ;;
        *)    echo "$HOME/.profile" ;;
    esac
}

# ── Desinstalar ──────────────────────────────────────────────────────────

if [ "${FUJI_DESINSTALAR:-}" = "1" ]; then
    rm -rf "$DESTINO"
    if grep -q "$MARCA" "$BIN/fuji" 2>/dev/null; then rm -f "$BIN/fuji"; fi
    echo "Fuji removida de $DESTINO e $BIN/fuji."
    if [ "${FUJI_SEM_PATH:-}" != "1" ]; then
        RC="$(arquivo_do_shell)"
        if [ -f "$RC" ] && grep -q "$MARCA" "$RC"; then
            echo "A linha do PATH ficou em $RC (marcada com \"$MARCA\"); pode apagar à mão se quiser."
        fi
    fi
    exit 0
fi

# ── 1. Qual pacote ───────────────────────────────────────────────────────

case "$(uname -s)" in
    Linux)  SISTEMA="linux" ;;
    Darwin) SISTEMA="macos" ;;
    *)      erro "Sistema $(uname -s) sem Fuji pronta." \
                 "No Windows, use o install.ps1 (veja o README)." ;;
esac

case "$(uname -m)" in
    x86_64|amd64)  ARQ="x64" ;;
    arm64|aarch64) ARQ="arm64" ;;
    *) erro "Processador $(uname -m) sem Fuji pronta (só 64 bits: x64 e arm64)." \
            "Raspberry Pi: precisa do Raspberry Pi OS de 64 bits." \
            "Outra saída: a instalação com Python, no README." ;;
esac
SUFIXO="-$SISTEMA-$ARQ.tar.gz"

# ── 2. Qual versão ───────────────────────────────────────────────────────

BAIXADOR="$(baixador)" || exit 1   # o erro já saiu na tela

TAG="${FUJI_VERSAO:-}"
if [ -z "$TAG" ]; then
    # 1º: o endereço /releases/latest do site redireciona para a tag da última
    # versão estável (não gasta o limite de 60 consultas por hora da API, que
    # uma sala de aula inteira atrás do mesmo IP esgotaria).
    if [ "$BAIXADOR" = curl ]; then
        FINAL="$(curl -fsSLI -o /dev/null -w '%{url_effective}' "https://github.com/$REPO/releases/latest" 2>/dev/null || true)"
    else
        FINAL="$(wget -q -S --spider --max-redirect=0 "https://github.com/$REPO/releases/latest" 2>&1 \
                 | tr -d '\r' | sed -n 's/^ *Location: *//p' | head -n 1 || true)"
    fi
    case "$FINAL" in */releases/tag/*) TAG="${FINAL##*/releases/tag/}" ;; esac
    if [ -z "$TAG" ]; then
        # Sem versão estável ainda: pega a release mais nova (pode ser pré-release).
        # 2º: a API, que só lista release já publicada.
        TAG="$(baixar "https://api.github.com/repos/$REPO/releases?per_page=10" - 2>/dev/null \
               | sed -n 's/.*"tag_name": *"\([^"]*\)".*/\1/p' | head -n 1 || true)"
        if [ -z "$TAG" ]; then
            # 3º: a API recusa (403) quem passou de 60 consultas por hora no mesmo
            # IP, e no Brasil muita gente divide IP com a operadora. O feed
            # releases.atom do site não tem esse limite e vem da mais nova para a
            # mais velha. Ele lista também tag que ainda não virou release (os
            # minutos em que os pacotes estão sendo montados), então só vale a
            # primeira que já tem o SHA256SUMS.txt publicado.
            for CANDIDATA in $(baixar "https://github.com/$REPO/releases.atom" - 2>/dev/null \
                               | sed -n 's|.*/releases/tag/\([^"/?#]*\)".*|\1|p' | head -n 5); do
                if baixar "https://github.com/$REPO/releases/download/$CANDIDATA/SHA256SUMS.txt" - \
                       > /dev/null 2>&1; then
                    TAG="$CANDIDATA"
                    break
                fi
            done
        fi
        [ -n "$TAG" ] && echo "  Ainda não há versão estável; instalando a pré-release $TAG."
    fi
fi
[ -n "$TAG" ] || erro "Não deu para descobrir a versão no GitHub." \
                      "Confira a internet e rode de novo."

BASE="https://github.com/$REPO/releases/download/$TAG"
TEMP="$(mktemp -d 2>/dev/null || mktemp -d -t fuji)"
trap 'rm -rf "$TEMP"' EXIT

# ── 3. Baixar e conferir o SHA-256 ───────────────────────────────────────

echo "  → Baixando a Fuji $TAG..."
baixar "$BASE/SHA256SUMS.txt" "$TEMP/SHA256SUMS.txt" \
    || erro "Não achei a versão $TAG (ou ela não tem SHA256SUMS.txt)." \
            "Versões publicadas: https://github.com/$REPO/releases"

LINHA="$(grep -e "$SUFIXO\$" "$TEMP/SHA256SUMS.txt" | head -n 1 || true)"
[ -n "$LINHA" ] || erro "A versão $TAG não tem pacote para $SISTEMA $ARQ."
ESPERADO="$(echo "$LINHA" | cut -d' ' -f1)"
NOME="$(echo "$LINHA" | sed 's/^[0-9a-fA-F]*[ *]*//')"

baixar "$BASE/$NOME" "$TEMP/$NOME" \
    || erro "O download de $NOME falhou." "Confira a internet e rode de novo."

OBTIDO="$(sha256 "$TEMP/$NOME")"
if [ "$OBTIDO" != "$ESPERADO" ]; then
    erro "O arquivo baixado não bate com o SHA-256 publicado." \
         "Esperado: $ESPERADO" \
         "Obtido:   $OBTIDO" \
         "Nada foi instalado. Tente de novo; se repetir, avise em" \
         "  https://github.com/$REPO/issues"
fi
echo "  ✓ SHA-256 confere"

# ── 4. Extrair e trocar a pasta ──────────────────────────────────────────

mkdir -p "$TEMP/extraido"
tar -xzf "$TEMP/$NOME" -C "$TEMP/extraido"
[ -x "$TEMP/extraido/fuji/fuji" ] || erro "O pacote $NOME veio sem fuji/fuji." \
                                         "Avise em https://github.com/$REPO/issues"
mkdir -p "$DESTINO" "$BIN"
rm -rf "$PASTA"
mv "$TEMP/extraido/fuji" "$PASTA"
# Um script que chama o executável (e não um link): o executável acha a
# pasta _internal ao lado dele sem depender de como cada sistema segue links.
if [ -e "$BIN/fuji" ] && ! grep -q "$MARCA" "$BIN/fuji" 2>/dev/null; then
    erro "Já existe um $BIN/fuji que não foi este instalador que criou." \
         "Apague ou renomeie esse arquivo e rode de novo."
fi
printf '#!/bin/sh\n%s\nexec "%s/fuji" "$@"\n' "$MARCA" "$PASTA" > "$BIN/fuji"
chmod +x "$BIN/fuji"

# ── 5. PATH ──────────────────────────────────────────────────────────────

NO_PATH=1
case ":$PATH:" in *":$BIN:"*) NO_PATH=0 ;; esac
RC=""
if [ "$NO_PATH" = "1" ] && [ "${FUJI_SEM_PATH:-}" != "1" ]; then
    RC="$(arquivo_do_shell)"
    if ! { [ -f "$RC" ] && grep -q "$MARCA" "$RC"; }; then
        printf '\n%s\nexport PATH="%s:$PATH"\n' "$MARCA" "$BIN" >> "$RC"
        echo "  ✓ $BIN colocada no PATH em $RC"
    fi
fi

# ── 6. Conferir ──────────────────────────────────────────────────────────

VERSAO="$("$BIN/fuji" --version)" \
    || erro "A Fuji foi instalada mas não respondeu." \
            "Reporte em https://github.com/$REPO/issues"

echo ""
echo "╔════════════════════════════════════════════╗"
echo "║            Fuji instalada!                 ║"
echo "╚════════════════════════════════════════════╝"
echo ""
echo "  $VERSAO  (em $PASTA)"
echo ""
if [ "$NO_PATH" = "1" ]; then
    echo "  Abra um terminal NOVO (ou rode: export PATH=\"$BIN:\$PATH\") e rode:"
else
    echo "  Agora é só rodar:"
fi
echo "    fuji --repl"
echo ""
echo "  Para atualizar, rode este instalador de novo."
echo ""
