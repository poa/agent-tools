# Установка инструментов: Linux и Windows

Инструменты: rg, jq, yq, sd, fd, ast-grep.

## Установка Cargo (Rust)

Cargo устанавливается вместе с Rust. Устанавливайте Rust через rustup. Сайт: https://rustup.rs

Linux и Windows (Git Bash, WSL):

```
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
```

После установки откройте новый терминал или выполните `source "$HOME/.cargo/env"`. rustup добавит каталог `~/.cargo/bin` в PATH.

Windows:

| Способ | Команда |
|---|---|
| winget | `winget install Rustlang.Rustup` |
| Chocolatey | `choco install rustup` |
| Scoop | `scoop install rustup` |
| Установщик | https://rustup.rs — файл rustup-init.exe |

После установки перезапустите терминал, чтобы обновился PATH.

Общие замечания:

- `winget` входит в Windows 10 и Windows 11. Chocolatey (`choco`) и Scoop (`scoop`) установите отдельно.
- Команды для установки из GitHub releases рассчитаны на архитектуру x86_64. Для ARM64 замените `x86_64` на `aarch64`; в yq замените `yq_linux_amd64` на `yq_linux_arm64`.
- Добавьте `~/.local/bin` в PATH, если его там нет: `export PATH="$HOME/.local/bin:$PATH"`

## rg (ripgrep)

Быстрый поиск текста в файлах. Сайт: https://github.com/BurntSushi/ripgrep

Linux:

| Способ | Команда |
|---|---|
| Debian, Ubuntu | `sudo apt install ripgrep` |
| Fedora | `sudo dnf install ripgrep` |
| Arch | `sudo pacman -S ripgrep` |

Установка из GitHub releases:

```
mkdir -p ~/.local/bin && curl -sL https://github.com/BurntSushi/ripgrep/releases/download/16.0.0/ripgrep-16.0.0-x86_64-unknown-linux-musl.tar.gz -o /tmp/rg.tar.gz && tar -xzf /tmp/rg.tar.gz -C /tmp && mv /tmp/ripgrep-16.0.0-x86_64-unknown-linux-musl/rg ~/.local/bin/ && chmod +x ~/.local/bin/rg && rm -rf /tmp/rg.tar.gz /tmp/ripgrep-16.0.0-x86_64-unknown-linux-musl
```

Windows:

| Способ | Команда |
|---|---|
| winget | `winget install BurntSushi.ripgrep.MSVC` |
| Chocolatey | `choco install ripgrep` |
| Scoop | `scoop install ripgrep` |

## jq

Обработка JSON в командной строке. Сайт: https://jqlang.github.io/jq/

Linux:

| Способ | Команда |
|---|---|
| Debian, Ubuntu | `sudo apt install jq` |
| Fedora | `sudo dnf install jq` |
| Arch | `sudo pacman -S jq` |

Windows:

| Способ | Команда |
|---|---|
| winget | `winget install jqlang.jq` |
| Chocolatey | `choco install jq` |
| Scoop | `scoop install jq` |

## yq

Обработка YAML в командной строке. Используйте форк Mike Farah: https://github.com/mikefarah/yq

Пакет `yq` в репозиториях Debian и Ubuntu принадлежит другому проекту. Не используйте его.

Linux:

| Способ | Команда |
|---|---|
| Snap | `sudo snap install yq` |

Установка из GitHub releases:

```
mkdir -p ~/.local/bin && curl -sL https://github.com/mikefarah/yq/releases/download/v4.54.3/yq_linux_amd64 -o ~/.local/bin/yq && chmod +x ~/.local/bin/yq
```

Windows:

| Способ | Команда |
|---|---|
| Chocolatey | `choco install yq` |
| Scoop | `scoop install yq` |

Пакета yq в winget нет.

## sd

Поиск и замена текста в файлах. Сайт: https://github.com/chmln/sd

Linux:

| Способ | Команда |
|---|---|
| Cargo (нужен Rust) | `cargo install sd` |

Установка из GitHub releases:

```
mkdir -p ~/.local/bin && curl -sL https://github.com/chmln/sd/releases/download/v1.1.0/sd-v1.1.0-x86_64-unknown-linux-musl.tar.gz -o /tmp/sd.tar.gz && tar -xzf /tmp/sd.tar.gz -C /tmp && mv /tmp/sd-v1.1.0-x86_64-unknown-linux-musl/sd ~/.local/bin/ && chmod +x ~/.local/bin/sd && rm -rf /tmp/sd.tar.gz /tmp/sd-v1.1.0-x86_64-unknown-linux-musl
```

Windows:

| Способ | Команда |
|---|---|
| Scoop | `scoop install sd` |
| Chocolatey | `choco install sd` |
| Cargo (нужен Rust) | `cargo install sd` |

## fd

Быстрый поиск файлов. Сайт: https://github.com/sharkdp/fd

Linux:

| Способ | Команда |
|---|---|
| Debian, Ubuntu | `sudo apt install fd-find` |
| Fedora | `sudo dnf install fd-find` |
| Arch | `sudo pacman -S fd` |

Установка из GitHub releases:

```
mkdir -p ~/.local/bin && curl -sL https://github.com/sharkdp/fd/releases/download/v10.5.2/fd-v10.5.2-x86_64-unknown-linux-musl.tar.gz -o /tmp/fd.tar.gz && tar -xzf /tmp/fd.tar.gz -C /tmp && mv /tmp/fd-v10.5.2-x86_64-unknown-linux-musl/fd ~/.local/bin/ && chmod +x ~/.local/bin/fd && rm -rf /tmp/fd.tar.gz /tmp/fd-v10.5.2-x86_64-unknown-linux-musl
```

В Debian и Ubuntu после установки команда называется `fdfind`, а не `fd`. Создайте ссылку при необходимости: `sudo ln -s $(which fdfind) /usr/local/bin/fd`

Windows:

| Способ | Команда |
|---|---|
| winget | `winget install sharkdp.fd` |
| Chocolatey | `choco install fd` |
| Scoop | `scoop install fd` |

## ast-grep

Поиск и замена по синтаксическому дереву кода. Сайт: https://github.com/ast-grep/ast-grep

Работает на Linux и Windows:

| Способ | Команда |
|---|---|
| npm (нужен Node.js) | `npm install -g @ast-grep/cli` |
| Cargo (нужен Rust) | `cargo install ast-grep` |

Установка из GitHub releases (нужен `unzip`):

```
mkdir -p ~/.local/bin && curl -sL https://github.com/ast-grep/ast-grep/releases/download/0.51.3/app-x86_64-unknown-linux-gnu.zip -o /tmp/ast.zip && unzip -o /tmp/ast.zip ast-grep -d /tmp/ast && mv /tmp/ast/ast-grep ~/.local/bin/ast-grep && chmod +x ~/.local/bin/ast-grep && rm -rf /tmp/ast.zip /tmp/ast
```

Windows дополнительно:

| Способ | Команда |
|---|---|
| winget | `winget install ast-grep.ast-grep` |
| Scoop | `scoop install ast-grep` |