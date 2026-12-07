@echo off
cd /d "%~dp0"
powershell -NoProfile -Command "$py = (py -c 'import sys;print(sys.executable)').Trim(); $w = Join-Path (Split-Path $py) 'pythonw.exe'; $s = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'OpenActual.lnk')); $s.TargetPath = $w; $s.Arguments = '\"' + (Join-Path (Get-Location) 'openactual.py') + '\"'; $s.WorkingDirectory = (Get-Location).Path; $s.Save(); Write-Host 'OpenActual shortcut created on your Desktop.'"
pause
