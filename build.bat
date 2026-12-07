@echo off
cd /d "%~dp0"
py -m pip install --quiet --no-warn-script-location pywebview python-vlc pyinstaller || goto :err
py -m PyInstaller --noconfirm --clean --onefile --noconsole --name OpenActual --add-data "%CD%\shim.js;." --add-data "%CD%\ruffle;ruffle" --workpath "%TEMP%\OpenActual-build" --specpath "%TEMP%\OpenActual-build" --distpath dist openactual.py || goto :err
echo.
echo Done. Your program is dist\OpenActual.exe
if not defined CI pause
exit /b 0
:err
echo.
echo Build failed. Copy the text above and send it to Claude.
if not defined CI pause
exit /b 1
