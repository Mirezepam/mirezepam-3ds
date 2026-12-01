# Compila la app y la empaqueta como mirezepam.cia (instalable con FBI en la 3DS).
# Uso:  powershell -ExecutionPolicy Bypass -File cliente3ds\hacer_cia.ps1
# Necesita devkitPro (MSYS2 en C:\msys64) y makerom + bannertool (ver $herr abajo).
$ErrorActionPreference = "Stop"
$aqui = $PSScriptRoot
$herr = if ($env:MZP_HERRAMIENTAS) { $env:MZP_HERRAMIENTAS } else { "C:\Users\User\Downloads\neddygirl3ds\port3ds\tools\cia_bin" }
$makerom = Join-Path $herr "makerom\makerom.exe"
$bannertool = Join-Path $herr "bannertool\windows-x86_64\bannertool.exe"
foreach ($h in $makerom, $bannertool) { if (-not (Test-Path $h)) { throw "No encuentro $h (define MZP_HERRAMIENTAS)" } }

Write-Host "1/4 Compilando..."
& C:\msys64\usr\bin\bash.exe -lc "export DEVKITPRO=/opt/devkitpro DEVKITARM=/opt/devkitpro/devkitARM; cd '$($aqui -replace '\\','/' -replace '^C:','/c')' && make"
if ($LASTEXITCODE -ne 0) { throw "make fallo" }

Write-Host "2/4 Icono y banner..."
python (Join-Path $aqui "..\herramientas\generar_arte_cia.py")
$cia = Join-Path $aqui "cia"
& $bannertool makesmdh -s "Mirezepam" -l "Escritorio remoto para 3DS" -p "Mirezepam" -i "$cia\icon.png" -o "$cia\icon.smdh" | Out-Null
& $bannertool makebanner -i "$cia\banner.png" -a "$cia\banner.wav" -o "$cia\banner.bnr" | Out-Null

Write-Host "3/4 Empaquetando CIA..."
& $makerom -f cia -o "$aqui\mirezepam.cia" -elf "$aqui\mirezepam.elf" -rsf "$cia\mirezepam.rsf" `
    -icon "$cia\icon.smdh" -banner "$cia\banner.bnr" -exefslogo -target t -ver 2
if ($LASTEXITCODE -ne 0) { throw "makerom fallo" }

$t = (Get-Item "$aqui\mirezepam.cia").Length / 1KB
Write-Host ("4/4 Listo: {0}\mirezepam.cia ({1:N0} KB)" -f $aqui, $t)
