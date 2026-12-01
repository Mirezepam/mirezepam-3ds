@echo off
title Mirezepam host
cd /d "%~dp0"
python -c "import mss, PIL, cryptography, vgamepad" 2>nul || (
  echo Instalando dependencias...
  python -m pip install -r requirements.txt
)
rem Para usarlo por internet agrega:  --relay TU_SERVIDOR
python -u mirezepam_host.py %*
pause
