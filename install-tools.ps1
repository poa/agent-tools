<#
.SYNOPSIS
Idempotently installs/updates the CLI tools described in tools.md on
Windows: rg, jq, yq, sd, fd, ast-grep.

.DESCRIPTION
Installs each tool into $env:USERPROFILE\.local\bin and adds that
directory to the user PATH. When the tool has a winget package and winget
is available, winget is used first; otherwise (and always for yq and sd,
which have no winget package) a pinned GitHub release binary is downloaded
and verified by SHA-256 before use.

The download helper prefers native wget.exe when it is available, then
curl.exe, then falls back to Invoke-WebRequest.

Run it in Windows PowerShell (5.1 or newer) or PowerShell 7:
    powershell -ExecutionPolicy Bypass -File install-tools.ps1
    pwsh -File install-tools.ps1

Safe to re-run: every tool is checked for presence first.
#>

$ErrorActionPreference = 'Stop'

$BinDir = Join-Path $env:USERPROFILE '.local\bin'

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

function Write-Log  { Write-Host ("`n[*] " + $args[0]) }
function Write-Ok   { Write-Host ("    [ok] " + $args[0]) }
function Write-Warn { Write-Host ("    [!!] " + $args[0]) -ForegroundColor Yellow }

# Prefer wget.exe when present, then curl.exe, then Invoke-WebRequest.
function Get-Download {
    param([string]$Url, [string]$OutFile)

    if (Get-Command wget.exe -ErrorAction SilentlyContinue) {
        Write-Ok "downloading with wget.exe"
        & wget.exe -q "$Url" -O "$OutFile"
        if ($LASTEXITCODE -ne 0) { throw "wget.exe failed for $Url" }
    }
    elseif (Get-Command curl.exe -ErrorAction SilentlyContinue) {
        Write-Ok "downloading with curl.exe"
        & curl.exe -sSL "$Url" -o "$OutFile"
        if ($LASTEXITCODE -ne 0) { throw "curl.exe failed for $Url" }
    }
    else {
        Write-Ok "downloading with Invoke-WebRequest"
        Invoke-WebRequest -Uri "$Url" -OutFile "$OutFile" -UseBasicParsing
    }
}

function Confirm-Sha256 {
    param([string]$File, [string]$Expected)

    $actual = (Get-FileHash -Algorithm SHA256 -Path $File).Hash
    if ($actual -ine $Expected) {
        throw "checksum mismatch for $File: expected $Expected, got $actual"
    }
    Write-Ok "checksum verified"
}

function Add-BinDirToPath {
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    if ($userPath -and $userPath.IndexOf($BinDir, [StringComparison]::OrdinalIgnoreCase) -ge 0) {
        Write-Ok "$BinDir already in user PATH"
        return
    }
    $newPath = if ($userPath) { $userPath + ';' + $BinDir } else { $BinDir }
    [Environment]::SetEnvironmentVariable('Path', $newPath, 'User')
    $env:Path = $env:Path + ';' + $BinDir
    Write-Ok "Added $BinDir to user PATH"
}

# Install one pinned binary (or zip containing one) with SHA-256 check.
function Install-BinaryTool {
    param($Tool)

    $tmpDir = Join-Path $env:TEMP ("install-tools-" + $Tool.Name)
    if (Test-Path $tmpDir) { Remove-Item -Recurse -Force $tmpDir }
    New-Item -ItemType Directory -Path $tmpDir | Out-Null

    try {
        if ($Tool.ZipSub) {
            $archive = Join-Path $tmpDir 'download.zip'
            Get-Download -Url $Tool.ArchiveUrl -OutFile $archive
            Confirm-Sha256 -File $archive -Expected $Tool.Sha256

            $extract = Join-Path $tmpDir 'extract'
            Expand-Archive -Path $archive -DestinationPath $extract
            $source = Join-Path $extract $Tool.ZipSub
        }
        else {
            $source = Join-Path $tmpDir 'binary'
            Get-Download -Url $Tool.ArchiveUrl -OutFile $source
            Confirm-Sha256 -File $source -Expected $Tool.Sha256
        }

        if (-not (Test-Path -LiteralPath $source)) {
            throw "binary not found inside archive: $($Tool.ZipSub)"
        }

        New-Item -ItemType Directory -Force -Path $BinDir | Out-Null
        Copy-Item -LiteralPath $source -Destination (Join-Path $BinDir $Tool.Exe) -Force
        Write-Ok "installed $($Tool.Exe) to $BinDir"

        try {
            & (Join-Path $BinDir $Tool.Exe) --version 2>$null |
                Select-Object -First 1 |
                ForEach-Object { Write-Ok $_ }
        }
        catch {
            Write-Ok "version check skipped for $($Tool.Name)"
        }
    }
    finally {
        Remove-Item -Recurse -Force $tmpDir -ErrorAction SilentlyContinue
    }
}

# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------

$tools = @(
    @{
        Name = 'rg'
        Winget = 'BurntSushi.ripgrep.MSVC'
        Exe = 'rg.exe'
        ZipSub = 'ripgrep-16.0.0-x86_64-pc-windows-msvc/rg.exe'
        ArchiveUrl = 'https://github.com/BurntSushi/ripgrep/releases/download/16.0.0/ripgrep-16.0.0-x86_64-pc-windows-msvc.zip'
        Sha256 = 'f418ae83e63046a94a7b5f3a44bf3a169f66e689164856ecee02547131c73931'
    },
    @{
        Name = 'jq'
        Winget = 'jqlang.jq'
        Exe = 'jq.exe'
        ZipSub = $null
        ArchiveUrl = 'https://github.com/jqlang/jq/releases/download/jq-1.8.2/jq-windows-amd64.exe'
        Sha256 = 'a6fc67fedaf9128a3309a1e2ebb8b986aeccf70122ee46d2cb4849e423f0c627'
    },
    @{
        Name = 'yq'
        Winget = $null
        Exe = 'yq.exe'
        ZipSub = $null
        ArchiveUrl = 'https://github.com/mikefarah/yq/releases/download/v4.54.3/yq_windows_amd64.exe'
        Sha256 = '066ea0a09a282e47588ec1e1867280ff5ede458f7183617a2d99012e4e34f18a'
    },
    @{
        Name = 'sd'
        Winget = $null
        Exe = 'sd.exe'
        ZipSub = 'sd-v1.1.0-x86_64-pc-windows-msvc/sd.exe'
        ArchiveUrl = 'https://github.com/chmln/sd/releases/download/v1.1.0/sd-v1.1.0-x86_64-pc-windows-msvc.zip'
        Sha256 = '59837c2e7c911099aca1cc46b663bcdc5a949fd3e9fbbaf34fc73e5d5d71007c'
    },
    @{
        Name = 'fd'
        Winget = 'sharkdp.fd'
        Exe = 'fd.exe'
        ZipSub = 'fd-v10.5.2-x86_64-pc-windows-msvc/fd.exe'
        ArchiveUrl = 'https://github.com/sharkdp/fd/releases/download/v10.5.2/fd-v10.5.2-x86_64-pc-windows-msvc.zip'
        Sha256 = '7edac75ef96b7e9a01ebb251a21ee86ea365a09adcfb865f1ec3346a906153b6'
    },
    @{
        Name = 'ast-grep'
        Winget = 'ast-grep.ast-grep'
        Exe = 'ast-grep.exe'
        ZipSub = 'ast-grep.exe'
        ArchiveUrl = 'https://github.com/ast-grep/ast-grep/releases/download/0.51.3/app-x86_64-pc-windows-msvc.zip'
        Sha256 = '1f27ff60ee033bdfe5d7ea781a869e410b2d882d6c84a6afea8280fc4bbf0716'
    }
)

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if (-not [Environment]::Is64BitOperatingSystem) {
    Write-Warn "Only x64 binaries are provided; on 32-bit Windows use winget or choco/scoop manually."
}

foreach ($tool in $tools) {
    Write-Log "Checking $($tool.Name)"

    if (Get-Command $tool.Name -ErrorAction SilentlyContinue) {
        Write-Ok "$($tool.Name) already available: $((Get-Command $tool.Name).Source)"
        continue
    }

    if ($tool.Winget -and (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-Ok "installing via winget ($($tool.Winget))"
        & winget install --exact --id $tool.Winget --silent `
            --accept-package-agreements --accept-source-agreements
        if ($LASTEXITCODE -eq 0 -and (Get-Command $tool.Name -ErrorAction SilentlyContinue)) {
            Write-Ok "$($tool.Name) installed via winget"
            continue
        }
        Write-Warn "winget did not install $($tool.Name), falling back to binary download"
    }

    try {
        Install-BinaryTool -Tool $tool
    }
    catch {
        Write-Warn "installation of $($tool.Name) failed, skipping: $($_.Exception.Message)"
    }
}

Add-BinDirToPath

Write-Log "All tools checked/installed. Open a new terminal so the PATH change takes effect."
