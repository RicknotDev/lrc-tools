# lrc-tools Windows installer (PowerShell 5.1+ / PowerShell 7)
#
# From a clone:   powershell -ExecutionPolicy Bypass -File install.ps1 [options]
# From the web:   iwr -useb https://raw.githubusercontent.com/RicknotDev/lrc-tools/main/install.ps1 | iex
#
# Options:
#   -Minimal          base dependencies only
#   -Full             everything, including librosa (heavy: numba/llvmlite)
#   -Extras a,b       pick extras explicitly (default: fetch,tui)
#   -Ref REF          git branch/tag when not run from a clone (default: main)
#   -Python PATH      use this Python interpreter
#
# Installs into the active virtualenv/conda env if there is one, otherwise with pip --user.
# A first positional argument such as '.' or '.[full]' is still accepted.
# Keep this file ASCII-only: Windows PowerShell 5.1 reads BOM-less files as ANSI.

# "Continue", not "Stop": in Windows PowerShell 5.1, "Stop" turns any stderr line of a native
# command (python, pip) into a terminating error. Exit codes are checked explicitly instead.
$ErrorActionPreference = "Continue"
$script:LrcExit = 0

# Everything lives in a function that uses `return` instead of `exit`: when the script is
# piped through `iex`, `exit` would close the user's PowerShell window.
function Install-LrcTools([object[]]$ArgList) {
    $RepoUrl = "https://github.com/RicknotDev/lrc-tools"
    $MinMinor = 10
    $Extras = "fetch,tui"
    $Ref = "main"
    $PythonArg = $null
    $LocalSpec = $null

    $argv = @($ArgList | Where-Object { $null -ne $_ })
    for ($i = 0; $i -lt $argv.Count; $i++) {
        switch -Regex ($argv[$i]) {
            '^-(-)?minimal$' { $Extras = ""; continue }
            '^-(-)?full$'    { $Extras = "full"; continue }
            '^-(-)?extras$'  { $i++; $Extras = $argv[$i]; continue }
            '^-(-)?ref$'     { $i++; $Ref = $argv[$i]; continue }
            '^-(-)?python$'  { $i++; $PythonArg = $argv[$i]; continue }
            '^\.(\[.*\])?$'  { $LocalSpec = $argv[$i]; continue }
            default { Write-Host "Unknown option: $($argv[$i])" -ForegroundColor Red; $script:LrcExit = 2; return }
        }
    }

    Write-Host "============================================" -ForegroundColor Cyan
    Write-Host " lrc-tools installer for Windows" -ForegroundColor Cyan
    Write-Host "============================================" -ForegroundColor Cyan

    # -- Find Python >= 3.10 -------------------------------------------------
    # Each candidate is an array: the executable plus any fixed arguments (py launcher: -3).
    function Test-Python([string[]]$Cmd) {
        try {
            $exe = $Cmd[0]
            $rest = @($Cmd | Select-Object -Skip 1)
            & $exe @rest -c "import sys; sys.exit(0 if sys.version_info >= (3, $MinMinor) else 1)" 2>$null | Out-Null
            return ($LASTEXITCODE -eq 0)
        } catch {
            return $false
        }
    }

    $Py = $null
    if ($PythonArg) {
        if (-not (Test-Python @($PythonArg))) {
            Write-Host "Error: $PythonArg is not Python 3.$MinMinor+." -ForegroundColor Red
            $script:LrcExit = 1; return
        }
        $Py = @($PythonArg)
    } else {
        $candidates = @()
        foreach ($name in @("python", "python3")) {
            # The Microsoft Store "App Execution Alias" stub also shows up here; it exits with an
            # error when run, so Test-Python rejects it and we move on to the next candidate.
            $cmd = Get-Command $name -ErrorAction SilentlyContinue
            if ($cmd) { $candidates += , @($cmd.Source) }
        }
        if (Get-Command "py" -ErrorAction SilentlyContinue) {
            # Inside a venv/conda env, its own python must win; otherwise prefer the py launcher,
            # which finds python.org installs even when they are not on PATH.
            if ($env:VIRTUAL_ENV -or $env:CONDA_PREFIX) { $candidates += , @("py", "-3") }
            else { $candidates = @(, @("py", "-3")) + $candidates }
        }
        foreach ($c in $candidates) {
            if (Test-Python $c) { $Py = $c; break }
        }
    }

    if (-not $Py) {
        Write-Host "Error: Python 3.$MinMinor or newer was not found." -ForegroundColor Red
        Write-Host "  Install it with:  winget install Python.Python.3.12" -ForegroundColor Yellow
        Write-Host "  or download it from https://python.org (tick 'Add python.exe to PATH')." -ForegroundColor Yellow
        $script:LrcExit = 1; return
    }
    $PyExe = $Py[0]
    $PyArgs = @($Py | Select-Object -Skip 1)
    function Invoke-Py { & $PyExe @PyArgs @args }

    $pyver = Invoke-Py -c "import sys; print(sys.version.split()[0])"
    Write-Host "Python: $pyver ($($Py -join ' '))" -ForegroundColor Green

    # -- What to install -----------------------------------------------------
    $ScriptDir = $PSScriptRoot   # empty when piped through iex
    $Editable = @()
    $extrasSuffix = if ($Extras) { "[$Extras]" } else { "" }
    if ($LocalSpec) {
        if (-not $ScriptDir) { Write-Host "Error: '$LocalSpec' needs install.ps1 to be run from a clone." -ForegroundColor Red; $script:LrcExit = 1; return }
        $Spec = $ScriptDir + $LocalSpec.Substring(1)
        $Editable = @("-e")
    } elseif ($ScriptDir -and (Test-Path (Join-Path $ScriptDir "pyproject.toml")) -and
              (Select-String -Path (Join-Path $ScriptDir "pyproject.toml") -Pattern '^name = "lrc-tools"' -Quiet)) {
        $Spec = "$ScriptDir$extrasSuffix"
        $Editable = @("-e")
        Write-Host "Source: local clone ($ScriptDir, editable)"
    } else {
        $Spec = "lrc-tools$extrasSuffix @ git+$RepoUrl.git@$Ref"
        Write-Host "Source: $RepoUrl ($Ref)"
    }
    Write-Host ("Extras: " + $(if ($Extras) { $Extras } else { "none" }))

    # -- pip -----------------------------------------------------------------
    Invoke-Py -m pip --version 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "pip not found, running ensurepip..." -ForegroundColor Yellow
        Invoke-Py -m ensurepip --upgrade
        if ($LASTEXITCODE -ne 0) { Write-Host "Error: pip is not available." -ForegroundColor Red; $script:LrcExit = 1; return }
    }

    if ($Spec.StartsWith("lrc-tools") -and -not (Get-Command "git" -ErrorAction SilentlyContinue)) {
        Write-Host "Error: git is required to install from GitHub." -ForegroundColor Red
        Write-Host "  Install it with:  winget install Git.Git   (then reopen the terminal)" -ForegroundColor Yellow
        $script:LrcExit = 1; return
    }

    $inVenv = (Invoke-Py -c "import sys; print(int(sys.prefix != sys.base_prefix))") -eq "1" -or $env:CONDA_PREFIX
    $pipArgs = @("install", "--upgrade")
    if (-not $inVenv) { $pipArgs += "--user" }
    $pipArgs += $Editable
    $pipArgs += $Spec

    Write-Host ""
    Write-Host ("Installing lrc-tools" + $(if ($inVenv) { " into the active environment" } else { " with pip --user" }) + "...") -ForegroundColor Yellow
    Invoke-Py -m pip @pipArgs
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Installation failed (pip exit code $LASTEXITCODE)" -ForegroundColor Red
        $script:LrcExit = 1; return
    }

    # -- Verify --------------------------------------------------------------
    Write-Host ""
    Write-Host "Verifying installation..." -ForegroundColor Yellow
    $ver = Invoke-Py -c "from lrc_tools import __version__; print(__version__)" 2>$null
    if ($LASTEXITCODE -ne 0 -or -not $ver) {
        Write-Host "  Installation verification failed" -ForegroundColor Red
        $script:LrcExit = 1; return
    }
    Write-Host "  lrc-tools v$ver installed" -ForegroundColor Green

    # -- PATH: pip --user puts scripts in %APPDATA%\Python\PythonXY\Scripts ------
    if (-not $inVenv) {
        $scriptsDir = Invoke-Py -c "import os, sysconfig; print(sysconfig.get_path('scripts', os.name + '_user'))"
        if ($scriptsDir) {
            $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
            if (-not $userPath) { $userPath = "" }
            $entries = $userPath.Split(";") | Where-Object { $_ }
            if ($entries -notcontains $scriptsDir) {
                Write-Host "Adding $scriptsDir to user PATH..." -ForegroundColor Yellow
                $newPath = (@($entries) + $scriptsDir) -join ";"
                [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
                $env:Path = "$env:Path;$scriptsDir"
                Write-Host "  Added to PATH. Open a new terminal to use the commands everywhere." -ForegroundColor Green
            } else {
                Write-Host "Scripts directory already in PATH." -ForegroundColor Green
            }
        }
    }

    Write-Host ""
    Write-Host "Available commands:" -ForegroundColor Cyan
    Write-Host "  lrc-tools       # Open the TUI"
    Write-Host "  lrc-fetch       # Download lyrics"
    Write-Host "  lrc-processor   # Process lyrics to word-level"
    Write-Host "  lrc-vis         # Launch visualizer"
    Write-Host ""
    Write-Host "Quick start: lrc-tools" -ForegroundColor Green
}

# Pass the arguments as one array: splatting @args would let PowerShell bind "-Full" etc. as parameter names.
Install-LrcTools -ArgList $args
if ($PSCommandPath) { exit $script:LrcExit }
