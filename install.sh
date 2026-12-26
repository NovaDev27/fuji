#!/bin/sh
#
# install.sh — installs Fuji without needing Python (Linux and macOS).
#
# Downloads the Fuji package from the GitHub releases page, checks the SHA-256,
# extracts it into ~/.local/share/fuji and creates the command ~/.local/bin/fuji.
# Run it again to update.
#
# Use (one line, in the terminal):
#     curl -fsSL https://raw.githubusercontent.com/NovaDev27/fuji/master/install.sh | sh
#
# Options, as environment variables:
#     FUJI_VERSION=v0.3.0     installs that version (default: the latest stable;
#                             if there is no stable one yet, the newest pre-release)
#     FUJI_DEST=/path         installs into another folder (the command goes to FUJI_BIN)
#     FUJI_BIN=/path          folder of the fuji command (default: ~/.local/bin)
#     FUJI_NO_PATH=1          leaves the shell configuration file alone
#     FUJI_UNINSTALL=1        removes Fuji and the command
#
#     curl -fsSL .../install.sh | FUJI_VERSION=v0.3.0 sh
#
# Working on Fuji's own code (with Python): use install-dev.sh.

set -eu

WANT_VERSION="${FUJI_VERSION:-}"
WANT_DEST="${FUJI_DEST:-}"
NO_PATH_EDIT="${FUJI_NO_PATH:-}"
UNINSTALL="${FUJI_UNINSTALL:-}"

REPO="NovaDev27/fuji"
DEST="${WANT_DEST:-$HOME/.local/share/fuji}"
BIN="${FUJI_BIN:-$HOME/.local/bin}"
FOLDER="$DEST/fuji"                   # the package brings the folder fuji/ with the fuji program inside
MARK="# added by the Fuji installer"
OLD_MARK="# adicionado pelo instalador da Fuji"   # written by earlier versions

has_mark() {   # has_mark FILE
    grep -q -e "$MARK" -e "$OLD_MARK" "$1" 2>/dev/null
}

fail() {
    echo "" >&2
    echo "╔══ FUJI ERROR ═════════════════════════════" >&2
    for line in "$@"; do echo "║  $line" >&2; done
    echo "╚═══════════════════════════════════════════" >&2
    exit 1
}

downloader() {   # writes "curl" or "wget"
    # The curl installed by snap (Ubuntu suggests "sudo snap install curl" when
    # curl is missing) runs isolated and cannot write to the temporary folder.
    # In that case wget is used, as the uv and starship installers do.
    if command -v curl >/dev/null 2>&1; then
        case "$(command -v curl)" in
            /snap/*) ;;
            *) echo curl; return ;;
        esac
    fi
    if command -v wget >/dev/null 2>&1; then echo wget; return; fi
    case "$(command -v curl 2>/dev/null || true)" in
        /snap/*) fail "The curl installed by snap cannot save Fuji." \
                      "Swap it for the system curl and run this again:" \
                      "  sudo snap remove curl && sudo apt install curl" ;;
    esac
    fail "curl or wget is needed to download Fuji." \
         "On Debian/Ubuntu/Raspberry Pi OS: sudo apt install curl"
}

download() {   # download URL FILE   (FILE "-" = standard output)
    if [ "$DOWNLOADER" = curl ]; then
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
        fail "Found neither sha256sum nor shasum to check the download."
    fi
}

shell_file() {
    case "$(basename "${SHELL:-sh}")" in
        zsh)  echo "$HOME/.zshrc" ;;
        bash) if [ "$(uname -s)" = "Darwin" ]; then echo "$HOME/.bash_profile"; else echo "$HOME/.bashrc"; fi ;;
        *)    echo "$HOME/.profile" ;;
    esac
}

# ── Uninstall ────────────────────────────────────────────────────────────

if [ "$UNINSTALL" = "1" ]; then
    # Only Fuji's own folder: FUJI_DEST may be a folder with other things in it.
    rm -rf "$FOLDER"
    rmdir "$DEST" 2>/dev/null || true
    if has_mark "$BIN/fuji"; then rm -f "$BIN/fuji"; fi
    echo "Fuji removed from $FOLDER and $BIN/fuji."
    if [ "$NO_PATH_EDIT" != "1" ]; then
        RC="$(shell_file)"
        if [ -f "$RC" ] && has_mark "$RC"; then
            echo "The PATH line is still in $RC (under the comment \"added by the Fuji installer\", in English or Portuguese); delete it by hand if you like."
        fi
    fi
    exit 0
fi

# ── 1. Which package ─────────────────────────────────────────────────────

case "$(uname -s)" in
    Linux)  SYSTEM="linux" ;;
    Darwin) SYSTEM="macos" ;;
    *)      fail "There is no ready-made Fuji for the system $(uname -s)." \
                 "On Windows, use install.ps1 (see the README)." ;;
esac

case "$(uname -m)" in
    x86_64|amd64)  ARCH="x64" ;;
    arm64|aarch64) ARCH="arm64" ;;
    *) fail "There is no ready-made Fuji for the processor $(uname -m) (64 bits only: x64 and arm64)." \
            "Raspberry Pi: you need the 64-bit Raspberry Pi OS." \
            "Another way: install it with Python, see the README." ;;
esac
SUFFIX="-$SYSTEM-$ARCH.tar.gz"

# ── 2. Which version ─────────────────────────────────────────────────────

DOWNLOADER="$(downloader)" || exit 1   # the error is already on the screen

TAG="$WANT_VERSION"
if [ -z "$TAG" ]; then
    # 1st: the site address /releases/latest redirects to the tag of the latest
    # stable version (it does not spend the API limit of 60 requests per hour,
    # which a whole classroom behind the same IP would use up).
    if [ "$DOWNLOADER" = curl ]; then
        FINAL="$(curl -fsSLI -o /dev/null -w '%{url_effective}' "https://github.com/$REPO/releases/latest" 2>/dev/null || true)"
    else
        FINAL="$(wget -q -S --spider --max-redirect=0 "https://github.com/$REPO/releases/latest" 2>&1 \
                 | tr -d '\r' | sed -n 's/^ *Location: *//p' | head -n 1 || true)"
    fi
    case "$FINAL" in */releases/tag/*) TAG="${FINAL##*/releases/tag/}" ;; esac
    if [ -z "$TAG" ]; then
        # No stable version yet: take the newest release (it may be a pre-release).
        # 2nd: the API, which only lists releases already published.
        TAG="$(download "https://api.github.com/repos/$REPO/releases?per_page=10" - 2>/dev/null \
               | sed -n 's/.*"tag_name": *"\([^"]*\)".*/\1/p' | head -n 1 || true)"
        if [ -z "$TAG" ]; then
            # 3rd: the API refuses (403) whoever passed 60 requests per hour from
            # the same IP, and many people share an IP through their provider. The
            # site's releases.atom feed has no such limit and goes from the newest
            # to the oldest. It also lists tags that are not a release yet (the
            # minutes while the packages are being built), so only the first one
            # that already has SHA256SUMS.txt published counts.
            for CANDIDATE in $(download "https://github.com/$REPO/releases.atom" - 2>/dev/null \
                               | sed -n 's|.*/releases/tag/\([^"/?#]*\)".*|\1|p' | head -n 5); do
                if download "https://github.com/$REPO/releases/download/$CANDIDATE/SHA256SUMS.txt" - \
                       > /dev/null 2>&1; then
                    TAG="$CANDIDATE"
                    break
                fi
            done
        fi
        [ -n "$TAG" ] && echo "  There is no stable version yet; installing the pre-release $TAG."
    fi
fi
[ -n "$TAG" ] || fail "Could not find out the version on GitHub." \
                      "Check your internet and run this again."

BASE="https://github.com/$REPO/releases/download/$TAG"
TEMP="$(mktemp -d 2>/dev/null || mktemp -d -t fuji)"
trap 'rm -rf "$TEMP"' EXIT

# ── 3. Download and check the SHA-256 ────────────────────────────────────

echo "  → Downloading Fuji $TAG..."
download "$BASE/SHA256SUMS.txt" "$TEMP/SHA256SUMS.txt" \
    || fail "Could not find version $TAG (or it has no SHA256SUMS.txt)." \
            "Published versions: https://github.com/$REPO/releases"

LINE="$(grep -e "$SUFFIX\$" "$TEMP/SHA256SUMS.txt" | head -n 1 || true)"
[ -n "$LINE" ] || fail "Version $TAG has no package for $SYSTEM $ARCH."
EXPECTED="$(echo "$LINE" | cut -d' ' -f1)"
NAME="$(echo "$LINE" | sed 's/^[0-9a-fA-F]*[ *]*//')"

download "$BASE/$NAME" "$TEMP/$NAME" \
    || fail "The download of $NAME failed." "Check your internet and run this again."

ACTUAL="$(sha256 "$TEMP/$NAME")"
if [ "$ACTUAL" != "$EXPECTED" ]; then
    fail "The downloaded file does not match the published SHA-256." \
         "Expected: $EXPECTED" \
         "Got:      $ACTUAL" \
         "Nothing was installed. Try again; if it happens again, report it at" \
         "  https://github.com/$REPO/issues"
fi
echo "  ✓ SHA-256 matches"

# ── 4. Extract and swap the folder ───────────────────────────────────────

mkdir -p "$TEMP/extracted"
tar -xzf "$TEMP/$NAME" -C "$TEMP/extracted"
[ -x "$TEMP/extracted/fuji/fuji" ] || fail "The package $NAME came without fuji/fuji." \
                                          "Report it at https://github.com/$REPO/issues"
mkdir -p "$DEST" "$BIN"
rm -rf "$FOLDER"
mv "$TEMP/extracted/fuji" "$FOLDER"
# A script that calls the program (not a link): the program finds the _internal
# folder next to it without depending on how each system follows links.
if [ -e "$BIN/fuji" ] && ! has_mark "$BIN/fuji"; then
    fail "There is already a $BIN/fuji that this installer did not create." \
         "Delete or rename that file and run this again."
fi
printf '#!/bin/sh\n%s\nexec "%s/fuji" "$@"\n' "$MARK" "$FOLDER" > "$BIN/fuji"
chmod +x "$BIN/fuji"

# ── 5. PATH ──────────────────────────────────────────────────────────────

NOT_IN_PATH=1
case ":$PATH:" in *":$BIN:"*) NOT_IN_PATH=0 ;; esac
RC=""
if [ "$NOT_IN_PATH" = "1" ] && [ "$NO_PATH_EDIT" != "1" ]; then
    RC="$(shell_file)"
    if ! { [ -f "$RC" ] && { grep -q "$MARK" "$RC" || grep -q "$OLD_MARK" "$RC"; }; }; then
        printf '\n%s\nexport PATH="%s:$PATH"\n' "$MARK" "$BIN" >> "$RC"
        echo "  ✓ $BIN added to the PATH in $RC"
    fi
fi

# ── 6. Check ─────────────────────────────────────────────────────────────

VERSION="$("$BIN/fuji" --version)" \
    || fail "Fuji was installed but did not answer." \
            "Report it at https://github.com/$REPO/issues"

echo ""
echo "╔════════════════════════════════════════════╗"
echo "║            Fuji installed!                 ║"
echo "╚════════════════════════════════════════════╝"
echo ""
echo "  $VERSION  (in $FOLDER)"
echo ""
if [ "$NOT_IN_PATH" = "1" ]; then
    echo "  Open a NEW terminal (or run: export PATH=\"$BIN:\$PATH\") and run:"
else
    echo "  Now just run:"
fi
echo "    fuji --repl"
echo ""
echo "  To update, run this installer again."
echo ""
