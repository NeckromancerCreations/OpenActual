@echo off
cd /d "%~dp0"
py -m pip install --quiet --no-warn-script-location pywebview python-vlc || goto :err
py openactual.py %*
if errorlevel 1 goto :err
exit /b 0
:err
echo.
echo Something went wrong. Copy the text above and send it to Claude.
pause
