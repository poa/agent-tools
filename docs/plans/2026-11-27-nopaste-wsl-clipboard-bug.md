# nopaste WSL clipboard bug — plan

**Status**: in progress (local patch applied). Upstream Issue (option D) not yet filed.

**Patch file**: [`patches/nopaste-wsl.patch`](../../patches/nopaste-wsl.patch)

**Source changed**: `~/nothing/packages/nopaste/extensions/nopaste/clipboard.ts`

**Remaining steps**:
1. Restart pi and verify `alt+v` / `/paste` attaches a Win+Shift+S screenshot on WSL.
2. If verified, update the verification status below.
3. File an upstream Issue in `raquezha/nothing` using the details in this document.
4. When merged upstream, remove the local patch and this plan moves to `ideas/archive/`.

---

# Research notes

**Status (researched and locally patched)**: Written to support writing an upstream Issue for `raquezha/nothing` (option D).

**Reporter environment**:
- WSL2 (`WSL_DISTRO_NAME=Debian`), kernel `6.18.54.1-microsoft-standard-WSL2`
- Terminal `xterm-256color`, `WAYLAND_DISPLAY=wayland-0`, `DISPLAY=:0`
- pi 1.6.1, managed via `~/.pi/agent/bin/pi`

---

## Symptom

In pi, pasting a clipboard image with `alt+v` (nopaste shortcut) or `/paste` fails for screenshots:

> Warning: No supported image in clipboard (PNG, JPEG, GIF, WebP, or copied image file)

Repro:
1. Win+Shift+S screenshot (or copy an image in FastStone).
2. Paste in pi via `alt+v` / `/paste`.
3. Warning shown; no image attached.

---

## Root cause

The warning comes from the **`@raquezha/nopaste` extension**, not pi core. It overrides paste with its own clipboard reader in `packages/nopaste/extensions/nopaste/clipboard.ts`.

That reader:
1. Queries the Wayland clipboard via `wl-paste --list-types`.
2. Whitelists only `image/png`, `image/jpeg`, `image/webp`, `image/gif`.
3. Has **no** `image/bmp` handling.
4. Has **no** WSL PowerShell fallback to the Windows clipboard.

On WSL with Windows screenshots:
- Win+Shift+S copies the image to the **Windows** clipboard.
- WSLg mirrors it into the Wayland clipboard as **`image/bmp`**.
- BMP is not in nopaste's whitelist, so it returns "no supported image" and never reads the (working) Windows clipboard.

**Why pi core works but nopaste does not**: pi's own `readClipboardImage` (in pi-core, `dist/utils/clipboard-image.js`) **does** handle this:

```js
// 1. reads wl-paste image/bmp
// 2. if BMP -> converts to PNG via Photon (convertToPng)
// 3. on WSL, falls back to PowerShell reading the Windows clipboard
```

So the image data is readable — nopaste just replaces pi's smarter handler with a dumber one.

---

## Live verification (evidence)

With a screenshot in the clipboard at the time of probing:

**Wayland (`wl-paste --list-types`)**:
```
image/bmp
```

**Windows (`powershell.exe` Clipboard.GetImage)**:
```
HAS IMAGE 460x23
```

**Pi's exact PowerShell script runs reliably** (returns `empty` only because clipboard was empty at that probe):
```
Add-Type -AssemblyName System.Windows.Forms; Add-Type -AssemblyName System.Drawing; ...
```
Verified pi's scripts depend on loading **both** assemblies; loading only `System.Windows.Forms` intermittently throws `Unable to find type [System.Windows.Forms.Clipboard]`.

---

## Fix that works (applied locally)

Added a WSL PowerShell fallback in `clipboard.ts`, modeled on pi core:

- After the wayland/xclip provider loop, on WSL, read the Windows clipboard:
  - `wslpath -w <tmpfile.png>`
  - run `powershell.exe -NoProfile -Command` to `[Clipboard]::GetImage()` and save as PNG.
- Detects WSL via `WSL_DISTRO_NAME` / `WSLENV` / `/proc/version` microsoft match.
- Typecheck passes: `npx tsc --noEmit`.

Verification state: patch generated and saved to `~/patches/nopaste-wsl.patch`; reapplies cleanly after `git stash`/`git apply`. **Not yet exercised end-to-end** in a restarted pi at time of writing — restart + `alt+v` test is pending.

---

## Upstream Issue suggestions

**Expected behavior**: On WSL, nopaste should paste a Windows screenshot even though Wayland exposes it as `image/bmp`.

**Actual behavior**: nopaste reports "No supported image in clipboard" because BMP is not whitelisted and there is no Windows-clipboard fallback.

**Proposed fix (mirrors pi core)**:
1. Accept `image/bmp` from Wayland and convert to PNG, **or**
2. Add a WSL PowerShell fallback reading the Windows clipboard (same approach as pi core `clipboard-image.js`), **or**
3. Both — read Wayland BMP and convert, with PowerShell as last resort (belt-and-braces; pi core does the conversion AND the fallback).

**Acceptance criteria**:
- `alt+v` / `/paste` attaches a Win+Shift+S screenshot on WSL.
- Adding a Windows-clipboard fallback must keep macOS behavior intact (the darwin `swift` path is unaffected).
- Reading the clipboard must remain async and respect the existing `MAX_IMAGE_BYTES` / `checkedImage` limits.

**Related upstream defect**: nopaste discounts the possibility that `powershell.exe` needs both `System.Windows.Forms` and `System.Drawing` loaded (documented here as ancillary, only relevant to reimplementing the script).

---

## Notes / caveats

- `~/.nothing` does not exist; the relevant path is `~/.local/share/nothing` (cache) and `~/nothing` (monorepo source).
- Separate unrelated issue found: `~/.pi/agent/extensions/full-status-line.ts` crashes pi footer rendering (`ReferenceError: ctx is not defined`, `Unknown theme color: info`). Independent of this bug.