@echo off
rem Genera dist\MirezepamSetup.exe: el instalador de la app del PC (lleva Mirezepam.exe dentro).
cd /d "%~dp0"
call "%~dp0hacer_exe.bat" || exit /b 1
python -m PyInstaller --noconfirm --onefile --windowed --name MirezepamSetup --icon "%~dp0mirezepam.ico" ^
  --add-data "%~dp0..\dist\Mirezepam.exe;." --add-data "%~dp0mirezepam.ico;." ^
  --add-data "%~dp0fuentes\PixelifySans.ttf;." ^
  --distpath "%~dp0..\dist" --workpath "%~dp0..\build_pc" --specpath "%~dp0..\build_pc" instalador.py
echo.
echo Listo: dist\MirezepamSetup.exe
