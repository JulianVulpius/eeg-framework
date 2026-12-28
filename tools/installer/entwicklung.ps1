param(
    [Parameter(Mandatory = $true)][string]$Target,
    [Parameter(Mandatory = $true)][string]$Repo,
    [string]$Language = 'de',
    [string]$Log = "$env:LOCALAPPDATA\EEG Framework Entwicklung\einrichtung.log"
)
$ErrorActionPreference = 'Continue'
New-Item -ItemType Directory -Force -Path (Split-Path $Log) | Out-Null
Start-Transcript -Path $Log -Force | Out-Null
$Host.UI.RawUI.WindowTitle = 'EEG Framework - Dev Installer'

function Say([string]$de, [string]$en) {
    if ($Language -eq 'de') { Write-Host $de } else { Write-Host $en }
}

function Stop-With([int]$code, [string]$de, [string]$en) {
    Write-Host ''
    Say "FEHLER: $de" "ERROR: $en"
    Stop-Transcript | Out-Null
    Read-Host (& { if ($Language -eq 'de') { 'Zum Schließen Enter drücken' } else { 'Press Enter to close' } }) | Out-Null
    exit $code
}

function Update-Path {
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

function Install-Package([string]$id, [string]$name, [string[]]$extra = @()) {
    Say "  $name wird mit winget installiert (kostenlos) ..." "  Installing $name with winget (free) ..."
    & winget install -e --id $id --source winget --accept-package-agreements --accept-source-agreements @extra
    if ($LASTEXITCODE -ne 0) { Stop-With 2 "$name ließ sich nicht installieren (winget: $LASTEXITCODE)." "$name could not be installed (winget: $LASTEXITCODE)." }
    Update-Path
}

function Find-Python {
    $candidates = @()
    foreach ($name in @('python', 'py')) {
        $command = Get-Command $name -ErrorAction SilentlyContinue
        if ($command -and $command.Source -notlike '*\WindowsApps\*') { $candidates += $command.Source }
    }
    $candidates += Get-ChildItem -Path "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe", "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | ForEach-Object FullName
    foreach ($candidate in $candidates) {
        $arguments = @()
        if ((Split-Path $candidate -Leaf) -ieq 'py.exe') { $arguments = @('-3') }
        & $candidate @arguments -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' 2>&1 | Out-Null
        if ($LASTEXITCODE -eq 0) {
            $env:PYTHONIOENCODING = 'utf-8'
            [Console]::OutputEncoding = [Text.Encoding]::UTF8
            $real = & $candidate @arguments -c 'import sys; print(sys.executable)'
            return $real.Trim()
        }
    }
    return $null
}

function Test-Node {
    $node = Get-Command node -ErrorAction SilentlyContinue
    if (-not $node) { return $false }
    try {
        $parts = ((& node --version) -replace '^v', '').Split('.')
        $major = [int]$parts[0]; $minor = [int]$parts[1]
    }
    catch { return $false }
    return ($major -eq 20 -and $minor -ge 19) -or ($major -eq 22 -and $minor -ge 12) -or ($major -ge 23)
}

Say 'EEG Framework - Projektordner einrichten' 'EEG Framework - set up the project folder'
Say "Ordner: $Target" "Folder: $Target"
Write-Host ''

if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    Stop-With 3 'winget fehlt. Bitte den App-Installer aus dem Microsoft Store installieren (kostenlos) und danach diese Setup-Datei noch einmal starten.' 'winget is missing. Please install the App Installer from the Microsoft Store (free), then start this setup file again.'
}

Say '[1/4] Git' '[1/4] Git'
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Install-Package 'Git.Git' 'Git' }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Stop-With 4 'Git ist installiert, aber noch nicht zu finden. Bitte die Setup-Datei noch einmal starten.' 'Git is installed but cannot be found yet. Please start the setup file again.' }

Say '[2/4] Python 3.12 oder neuer' '[2/4] Python 3.12 or newer'
$python = Find-Python
if (-not $python) {
    Install-Package 'Python.Python.3.13' 'Python 3.13' @('--scope', 'user')
    $python = Find-Python
}
if (-not $python) { Stop-With 5 'Python ist installiert, aber noch nicht zu finden. Bitte die Setup-Datei noch einmal starten.' 'Python is installed but cannot be found yet. Please start the setup file again.' }
Say "  $python" "  $python"

Say '[3/4] Node.js' '[3/4] Node.js'
if (-not (Test-Node)) { Install-Package 'OpenJS.NodeJS.LTS' 'Node.js (LTS)' }

Say '[4/4] Das Projekt von GitHub' '[4/4] The project from GitHub'
if (Test-Path (Join-Path $Target '.git')) {
    & git -C $Target pull --ff-only
    if ($LASTEXITCODE -ne 0) { Stop-With 6 'git pull hat nicht geklappt (eigene Änderungen im Ordner?).' 'git pull did not work (own changes in the folder?).' }
}
else {
    New-Item -ItemType Directory -Force -Path $Target | Out-Null
    & git clone $Repo $Target
    if ($LASTEXITCODE -ne 0) { Stop-With 7 "git clone von $Repo hat nicht geklappt." "git clone of $Repo did not work." }
}

Write-Host ''
Say 'Jetzt öffnet sich die Einrichtung des Projekts in einem eigenen Fenster; am Ende startet das EEG Framework.' 'Now the setup of the project opens in a window of its own; at the end the EEG Framework starts.'
$pythonw = Join-Path (Split-Path $python) 'pythonw.exe'
if (Test-Path $pythonw) {
    Start-Process -FilePath $pythonw -ArgumentList @("`"$Target\tools\einrichtfenster.py`"", 'danach-starten') -WorkingDirectory $Target
}
else {
    & $python "$Target\tools\einrichten.py"
}
Stop-Transcript | Out-Null
exit 0
