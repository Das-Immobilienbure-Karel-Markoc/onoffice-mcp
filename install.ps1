# onOffice MCP — Installation für Windows (PowerShell).
#
# Installiert den MCP-Server und startet direkt die Einrichtung.
# Python muss NICHT vorinstalliert sein: uv bringt sich ein passendes mit.
#
# Aufruf:   .\install.ps1
# Optionen werden an die Einrichtung durchgereicht, z. B.:
#           .\install.ps1 --server-name onoffice-zweitversion

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

function Write-Line { Write-Host ("=" * 60) }

Write-Line
Write-Host "  onOffice MCP - Installation"
Write-Line
Write-Host ""

# ------------------------------------------------------------- Schritt 1: uv
if (Get-Command uv -ErrorAction SilentlyContinue) {
    Write-Host "[1/3] uv ist vorhanden ($(uv --version))."
} else {
    Write-Host "[1/3] uv wird installiert (einmalig, ca. 15 Sekunden) ..."
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
    # uv landet in %USERPROFILE%\.local\bin - fuer diesen Lauf bekannt machen.
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
    if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
        Write-Host "  x uv wurde installiert, ist aber nicht auffindbar." -ForegroundColor Red
        Write-Host "    Bitte PowerShell neu oeffnen und .\install.ps1 erneut starten."
        exit 1
    }
    Write-Host "  ok uv installiert."
}

# ------------------------------------------------- Schritt 2: Server bauen
Write-Host ""
Write-Host "[2/3] onOffice-MCP wird installiert ..."
# --reinstall ist Absicht: ohne das Flag verwendet uv bei gleicher
# Versionsnummer ein gecachtes Wheel und installiert stillschweigend alten Code.
uv tool install --force --reinstall "$ScriptDir"
if ($LASTEXITCODE -ne 0) {
    Write-Host "  x Installation fehlgeschlagen (siehe Ausgabe oben)." -ForegroundColor Red
    Write-Host "    Bitte diese Ausgabe an den Workshop-Veranstalter schicken."
    exit 1
}
try { uv tool update-shell | Out-Null } catch { }

$SetupBin = Join-Path (uv tool dir) "onoffice-mcp\Scripts\onoffice-mcp-setup.exe"
if (-not (Test-Path $SetupBin)) {
    $SetupBin = Join-Path (uv tool dir --bin) "onoffice-mcp-setup.exe"
}
if (-not (Test-Path $SetupBin)) {
    Write-Host "  x Die Einrichtung wurde nach der Installation nicht gefunden." -ForegroundColor Red
    Write-Host "    Bitte diese Ausgabe an den Workshop-Veranstalter schicken."
    exit 1
}
Write-Host "  ok Installiert."

# ------------------------------------------------ Schritt 3: Einrichtung
Write-Host ""
Write-Host "[3/3] Einrichtung startet ..."
Write-Host ""
& $SetupBin @args
exit $LASTEXITCODE
