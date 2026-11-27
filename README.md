## Agent Tools
### Pi

Портативные настройки Pi-агента живут в каталоге [`pi/`](pi/) этого репозитория:

| Артефакт | Назначение |
|---|---|
| `pi/extensions/status-bar.ts` | Кастомный футер: цветная строка 1 (`user@host:path ⎇ branch`) с палитрой из `footer-info.md`, выровненное вправо имя сессии, метрики токенов/tok/s, контекст по `getContextUsage()`, статусы расширений. |
| `pi/extensions/titlebar-spinner.ts` | Спиннер в заголовке вкладки терминала во время работы агента. |
| `pi/extensions/dump-prompt.ts` | Команда `/dump-prompt [path]`: пишет текущий эффективный системный промпт в файл и печатает сводку. Без `path` — `/tmp/pi-system-prompt.txt`. |
| `pi/keybindings.json` | Биндинги: `ctrl+-`/`alt+z` undo и др. |
| `pi/install.sh` | Установщик: симлинкует расширения и keybindings в `~/.pi/agent/`, бэкапит существующие keybindings. Не трогает `settings.json`/`mindsets.json`. |

Палитра цветов футера описана в [`footer-info.md`](footer-info.md).

### Установка на другой машине

```bash
git clone <ваш-агент-tools-remote>
cd agent-tools
bash pi/install.sh   # симлинкует расширения и keybindings
```

Затем в Pi: `/reload`, потом `/status-bar` (включить кастомный футер).

## Заметки

- **Симлинки, а не копии**: `install.sh` создаёт симлинки из `pi/extensions/` в
  `~/.pi/agent/extensions/`. Изменения в репо подхватываются после `git pull`
  (на другой машине) и `/reload` (в Pi). Не редактируйте файлы через
  `~/.pi/agent/extensions/` — правьте исходник в репо.
- **Активация команд**: расширения глобальные, но новые команды видны только
  после перезапуска Pi или `/reload`. Команды меню: `/status-bar`
  (переключатель футера), `/dump-prompt [path]` (дамп промпта).
- **`/dump-prompt`**: по умолчанию пишет в `/tmp/pi-system-prompt.txt`;
  путь относительно cwd, если передан. Сводка (байты, секции, число
  инструментов/скиллов) приходит в уведомление. Промпт собирается Pi
  в рантайме из многих источников — в JSONL сессии он лежит в поле
  `message.sections` первой системной записи.
- **Футер**: строка 1 — `user@host:path ⎇ branch` + имя сессии справа, путь
  сжимается под ширину окна с приоритетом текущей папки; строка 2 — метрики
  (`↑in ↓out RcacheRead CH% t/s ctx%:used/window`, стоимость `$` скрыта при
  нуле); строка 3 — статусы расширений (headroom/ponytail/noleaks), если есть.
  Палитра: `#99FFAA` user/branch, `#949494` разделитель, `#99AAFF` путь.
- **Компактация контекста**: `/compact` освобождает контекст без потери
  сессии; `/new` — полностью чистый старт; `/clear` чистит только экран TUI.

## Фикс буфера обмена nopaste (WSL)

Патч для WSL-вставки скриншотов (`#99FFAA`) лежит в [`patches/nopaste-wsl.patch`](patches/nopaste-wsl.patch),
полное описание — в [`docs/plans/2026-11-27-nopaste-wsl-clipboard-bug.md`](docs/plans/2026-11-27-nopaste-wsl-clipboard-bug.md).
`install.sh` его НЕ применяет (он живёт в отдельном репозитории `~/nothing`):

```bash
cd ~/nothing && git apply <айди>-tools/patches/nopaste-wsl.patch
```

