#!/usr/bin/env bash
#
# install-tools.sh
#
# Idempotently installs/updates the CLI tools described in tools.md:
#   - rg (ripgrep), jq, yq, sd, fd, ast-grep
# jq comes from the Debian repository; wget and unzip are installed too
# (wget downloads the binaries, ast-grep ships as a zip).
# Every GitHub binary is a pinned release verified by SHA-256 before it is
# made executable; see the *_VERSION / *_SHA256 constants below. Bump a
# version and refresh its checksums together.
#
# Target OS: Debian 12 (bookworm). Must be run as root (or via sudo).

set -euo pipefail

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

log()  { printf '\n[*] %s\n' "$1"; }
ok()   { printf '    [ok] %s\n' "$1"; }
warn() { printf '    [!!] %s\n' "$1" >&2; }

require_root() {
    if [[ $EUID -ne 0 ]]; then
        echo "This script must be run as root (use sudo)." >&2
        exit 1
    fi
}

apt_update_once() {
    # Run "apt-get update" at most once per script invocation.
    if [[ -z "${APT_UPDATED:-}" ]]; then
        apt-get update -y
        APT_UPDATED=1
    fi
}

check_sha256() {
    local file expected actual
    file="$1"
    expected="$2"
    actual="$(sha256sum "$file" | cut -d' ' -f1)"
    if [[ "$actual" != "$expected" ]]; then
        warn "checksum mismatch: expected ${expected}, got ${actual}"
        return 1
    fi
    ok "checksum verified (${actual})"
}

# ---------------------------------------------------------------------------
# apt packages: jq (tool), wget (this script), unzip (ast-grep)
# ---------------------------------------------------------------------------

install_apt_packages() {
    log "Checking jq, wget, unzip"

    local missing=()
    for pkg in jq wget unzip; do
        if dpkg -s "$pkg" >/dev/null 2>&1; then
            ok "${pkg} already installed"
        else
            missing+=("$pkg")
        fi
    done

    if [[ ${#missing[@]} -gt 0 ]]; then
        warn "Installing missing packages: ${missing[*]}"
        apt_update_once
        apt-get install -y "${missing[@]}"
    fi
}

# ---------------------------------------------------------------------------
# rg (ripgrep)
# ---------------------------------------------------------------------------

RG_VERSION="16.0.0"
RG_SHA256_x86_64_unknown_linux_musl="54268ab4643c00a290a29b0086066d64b3f56236dd805ec64629a86f9bd29fd0"
RG_SHA256_aarch64_unknown_linux_musl="374f1886be881e8e8683d7107278f7af1b6017fda75eb97de71f5783f42b0110"
RG_SHA256_armv7_unknown_linux_gnueabihf="34f84c03854e848fe468fef17621deb312fdc4eba793cbe2fb909f4665b4299c"

install_rg_binary() {
    local target="/usr/local/bin/rg"
    local arch triple expected_sha tmp_dir tmp_archive

    arch="$(dpkg --print-architecture)"
    case "$arch" in
        amd64) triple="x86_64-unknown-linux-musl" ;;
        arm64) triple="aarch64-unknown-linux-musl" ;;
        armhf) triple="armv7-unknown-linux-gnueabihf" ;;
        *)
            warn "Unsupported architecture '${arch}' for rg binary, skipping"
            return 1
            ;;
    esac

    case "$triple" in
        x86_64-unknown-linux-musl)    expected_sha="$RG_SHA256_x86_64_unknown_linux_musl" ;;
        aarch64-unknown-linux-musl)   expected_sha="$RG_SHA256_aarch64_unknown_linux_musl" ;;
        armv7-unknown-linux-gnueabihf) expected_sha="$RG_SHA256_armv7_unknown_linux_gnueabihf" ;;
    esac

    log "Installing rg ${RG_VERSION} binary (${triple}) to ${target}"

    tmp_dir="$(mktemp -d)"
    tmp_archive="${tmp_dir}/rg.tar.gz"
    wget -q "https://github.com/BurntSushi/ripgrep/releases/download/${RG_VERSION}/ripgrep-${RG_VERSION}-${triple}.tar.gz" -O "$tmp_archive"

    if ! check_sha256 "$tmp_archive" "$expected_sha"; then
        rm -rf "$tmp_dir"
        return 1
    fi

    tar -xzf "$tmp_archive" -C "$tmp_dir" --strip-components=1
    install -m 0755 "${tmp_dir}/rg" "$target"
    rm -rf "$tmp_dir"
    ok "$($target --version 2>&1 | head -n1)"
}

check_and_install_rg() {
    log "Checking rg installation"

    if command -v rg >/dev/null 2>&1; then
        ok "rg already present: $(command -v rg)"
    else
        warn "rg not found, installing binary from GitHub releases"
        install_rg_binary
    fi
}

# ---------------------------------------------------------------------------
# yq (binary from GitHub, NOT the Debian repo package which is a different
# project; if the Debian package is present, purge it and install the binary)
# ---------------------------------------------------------------------------

YQ_VERSION="v4.54.3"
YQ_SHA256_linux_amd64="129534601871538efe0ba4c5e62a34fb1d5f469bcb975c4fddeb467d82974973"
YQ_SHA256_linux_arm64="89f69310b61b68d1245065a1241d1fc843f7a36cd6103ffd77ad987613bd1b67"
YQ_SHA256_linux_arm="71311f235a15772e3e520e696f9399a60fe43c56db2813400b288411c4ef617c"

install_yq_binary() {
    local target="/usr/local/bin/yq"
    local arch bin_arch expected_sha tmp_file

    arch="$(dpkg --print-architecture)"
    case "$arch" in
        amd64) bin_arch="linux_amd64" ;;
        arm64) bin_arch="linux_arm64" ;;
        armhf) bin_arch="linux_arm" ;;
        *)
            warn "Unsupported architecture '${arch}' for yq binary, skipping"
            return 1
            ;;
    esac

    case "$bin_arch" in
        linux_amd64) expected_sha="$YQ_SHA256_linux_amd64" ;;
        linux_arm64) expected_sha="$YQ_SHA256_linux_arm64" ;;
        linux_arm)   expected_sha="$YQ_SHA256_linux_arm" ;;
    esac

    log "Installing yq ${YQ_VERSION} binary (${bin_arch}) to ${target}"
    tmp_file="$(mktemp)"
    wget -q "https://github.com/mikefarah/yq/releases/download/${YQ_VERSION}/yq_${bin_arch}" -O "$tmp_file"

    if ! check_sha256 "$tmp_file" "$expected_sha"; then
        rm -f "$tmp_file"
        return 1
    fi

    install -m 0755 "$tmp_file" "$target"
    rm -f "$tmp_file"
    ok "$($target --version 2>&1 | head -n1)"
}

check_and_fix_yq() {
    log "Checking yq installation"

    if dpkg -s yq >/dev/null 2>&1; then
        warn "yq is installed from the Debian repository (different project), removing it"
        apt-get remove -y --purge yq
        apt-get autoremove -y
        install_yq_binary
        return
    fi

    if command -v yq >/dev/null 2>&1; then
        ok "yq already present: $(command -v yq)"
    else
        warn "yq not found, installing binary from GitHub releases"
        install_yq_binary
    fi
}

# ---------------------------------------------------------------------------
# sd
# ---------------------------------------------------------------------------

SD_VERSION="v1.1.0"
SD_SHA256_x86_64_unknown_linux_musl="02f00f4777d43e8e95b7b8d49e1a0d6e502fed4b8e79c1c8b8063857a30caa2e"
SD_SHA256_aarch64_unknown_linux_musl="ec8c93c0533ff21f4851d11566808d4082544baf063d9b96ea77c27e98b7cd99"
SD_SHA256_armv7_unknown_linux_gnueabihf="4eeb5b285bbe44249ab64b2966394c540edaf56f94fa7ec9583e068b8fbff290"

install_sd_binary() {
    local target="/usr/local/bin/sd"
    local arch triple expected_sha tmp_dir tmp_archive

    arch="$(dpkg --print-architecture)"
    case "$arch" in
        amd64) triple="x86_64-unknown-linux-musl" ;;
        arm64) triple="aarch64-unknown-linux-musl" ;;
        armhf) triple="armv7-unknown-linux-gnueabihf" ;;
        *)
            warn "Unsupported architecture '${arch}' for sd binary, skipping"
            return 1
            ;;
    esac

    case "$triple" in
        x86_64-unknown-linux-musl)     expected_sha="$SD_SHA256_x86_64_unknown_linux_musl" ;;
        aarch64-unknown-linux-musl)    expected_sha="$SD_SHA256_aarch64_unknown_linux_musl" ;;
        armv7-unknown-linux-gnueabihf) expected_sha="$SD_SHA256_armv7_unknown_linux_gnueabihf" ;;
    esac

    log "Installing sd ${SD_VERSION} binary (${triple}) to ${target}"

    tmp_dir="$(mktemp -d)"
    tmp_archive="${tmp_dir}/sd.tar.gz"
    wget -q "https://github.com/chmln/sd/releases/download/${SD_VERSION}/sd-${SD_VERSION}-${triple}.tar.gz" -O "$tmp_archive"

    if ! check_sha256 "$tmp_archive" "$expected_sha"; then
        rm -rf "$tmp_dir"
        return 1
    fi

    tar -xzf "$tmp_archive" -C "$tmp_dir" --strip-components=1
    install -m 0755 "${tmp_dir}/sd" "$target"
    rm -rf "$tmp_dir"
    ok "$($target --version 2>&1 | head -n1)"
}

check_and_install_sd() {
    log "Checking sd installation"

    if command -v sd >/dev/null 2>&1; then
        ok "sd already present: $(command -v sd)"
    else
        warn "sd not found, installing binary from GitHub releases"
        install_sd_binary
    fi
}

# ---------------------------------------------------------------------------
# fd
# ---------------------------------------------------------------------------

FD_VERSION="v10.5.2"
FD_SHA256_x86_64_unknown_linux_musl="7e2d07fa2b8807642aaec67b7e2972a9fbe4db26fcb340a7372392db42b26694"
FD_SHA256_aarch64_unknown_linux_musl="63ea52cb31586e6d98efa2f06d73d542f16c7d0c4af0f07b579aaf9714cf907a"
FD_SHA256_arm_unknown_linux_gnueabihf="b60102951513f53ed36383a6afea0d09b14789d819fee8f37b4d32e44caf720c"

install_fd_binary() {
    local target="/usr/local/bin/fd"
    local arch triple expected_sha tmp_dir tmp_archive

    arch="$(dpkg --print-architecture)"
    case "$arch" in
        amd64) triple="x86_64-unknown-linux-musl" ;;
        arm64) triple="aarch64-unknown-linux-musl" ;;
        armhf) triple="arm-unknown-linux-gnueabihf" ;;
        *)
            warn "Unsupported architecture '${arch}' for fd binary, skipping"
            return 1
            ;;
    esac

    case "$triple" in
        x86_64-unknown-linux-musl)  expected_sha="$FD_SHA256_x86_64_unknown_linux_musl" ;;
        aarch64-unknown-linux-musl) expected_sha="$FD_SHA256_aarch64_unknown_linux_musl" ;;
        arm-unknown-linux-gnueabihf) expected_sha="$FD_SHA256_arm_unknown_linux_gnueabihf" ;;
    esac

    log "Installing fd ${FD_VERSION} binary (${triple}) to ${target}"

    tmp_dir="$(mktemp -d)"
    tmp_archive="${tmp_dir}/fd.tar.gz"
    wget -q "https://github.com/sharkdp/fd/releases/download/${FD_VERSION}/fd-${FD_VERSION}-${triple}.tar.gz" -O "$tmp_archive"

    if ! check_sha256 "$tmp_archive" "$expected_sha"; then
        rm -rf "$tmp_dir"
        return 1
    fi

    tar -xzf "$tmp_archive" -C "$tmp_dir" --strip-components=1
    install -m 0755 "${tmp_dir}/fd" "$target"
    rm -rf "$tmp_dir"
    ok "$($target --version 2>&1 | head -n1)"
}

check_and_install_fd() {
    log "Checking fd installation"

    if command -v fd >/dev/null 2>&1; then
        ok "fd already present: $(command -v fd)"
    else
        warn "fd not found, installing binary from GitHub releases"
        install_fd_binary
    fi
}

# ---------------------------------------------------------------------------
# ast-grep (ships as a zip; no armhf build)
# ---------------------------------------------------------------------------

AST_VERSION="0.51.3"
AST_SHA256_x86_64_unknown_linux_gnu="22803eb0c5bf83164fb7fd76d4721d355ecf0c8466ef47342c1ec7d80897ca47"
AST_SHA256_aarch64_unknown_linux_gnu="5b44fd68e78744934b359b07badce347d4197ed50b341d50f1f99d056ecedb08"

install_ast_grep_binary() {
    local target="/usr/local/bin/ast-grep"
    local arch triple expected_sha tmp_dir tmp_archive

    arch="$(dpkg --print-architecture)"
    case "$arch" in
        amd64) triple="x86_64-unknown-linux-gnu" ;;
        arm64) triple="aarch64-unknown-linux-gnu" ;;
        *)
            warn "No ast-grep build for architecture '${arch}', skipping"
            return 1
            ;;
    esac

    case "$triple" in
        x86_64-unknown-linux-gnu)  expected_sha="$AST_SHA256_x86_64_unknown_linux_gnu" ;;
        aarch64-unknown-linux-gnu) expected_sha="$AST_SHA256_aarch64_unknown_linux_gnu" ;;
    esac

    log "Installing ast-grep ${AST_VERSION} binary (${triple}) to ${target}"

    tmp_dir="$(mktemp -d)"
    tmp_archive="${tmp_dir}/ast-grep.zip"
    wget -q "https://github.com/ast-grep/ast-grep/releases/download/${AST_VERSION}/app-${triple}.zip" -O "$tmp_archive"

    if ! check_sha256 "$tmp_archive" "$expected_sha"; then
        rm -rf "$tmp_dir"
        return 1
    fi

    # The zip contains two binaries at the top level: ast-grep and sg.
    unzip -o "$tmp_archive" ast-grep -d "$tmp_dir" > /dev/null
    install -m 0755 "${tmp_dir}/ast-grep" "$target"
    rm -rf "$tmp_dir"
    ok "$($target --version 2>&1 | head -n1)"
}

check_and_install_ast_grep() {
    log "Checking ast-grep installation"

    if command -v ast-grep >/dev/null 2>&1; then
        ok "ast-grep already present: $(command -v ast-grep)"
    else
        warn "ast-grep not found, installing binary from GitHub releases"
        install_ast_grep_binary
    fi
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

usage() {
    cat <<EOF
Usage: $0 [-h|--help]

Idempotently installs/updates the CLI tools described in tools.md:
rg, jq, yq, sd, fd, ast-grep.

  -h, --help   Show this help and exit
EOF
}

main() {
    if [[ $# -gt 0 ]]; then
        case "$1" in
            -h|--help)
                usage
                exit 0
                ;;
            *)
                echo "Unknown option: $1" >&2
                usage >&2
                exit 1
                ;;
        esac
    fi

    require_root
    install_apt_packages
    check_and_fix_yq
    check_and_install_rg
    check_and_install_sd
    check_and_install_fd
    check_and_install_ast_grep

    log "All tools checked/installed."
}

main "$@"
