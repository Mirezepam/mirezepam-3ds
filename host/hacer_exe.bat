@echo off
rem Empaqueta la app del PC como un solo Mirezepam.exe (no hace falta Python para usarlo).
cd /d "%~dp0"
python -m pip install --quiet mss pillow cryptography vgamepad pystray pyinstaller
python -c "import mirezepam_app as A; A.imagen_pastilla(4).save('mirezepam.ico', sizes=[(16,16),(32,32),(48,48),(64,64)])"
python -m PyInstaller --noconfirm --onefile --windowed --name Mirezepam --icon "%~dp0mirezepam.ico" ^
  --add-data "%~dp0fuentes;fuentes" --collect-all vgamepad --hidden-import pystray._win32 ^
  --distpath "%~dp0..\dist" --workpath "%~dp0..\build_pc" --specpath "%~dp0..\build_pc" mirezepam_app.py
echo.
echo Listo: dist\Mirezepam.exe
