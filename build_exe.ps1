# Builds a single windowless executable: dist\Alerts.exe
# PyInstaller logs progress to stderr, which Windows PowerShell 5.1 would treat as an error
# under 'Stop', so success is judged by the exit code below instead.
Set-Location $PSScriptRoot

$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'

& $python -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name Alerts `
    --exclude-module tkinter `
    --icon alerts\ui\assets\alarm.ico `
    --add-data "alerts\ui\assets;alerts\ui\assets" `
    main.py

if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE" }
Write-Host "Built: $(Join-Path $PSScriptRoot 'dist\Alerts.exe')"
