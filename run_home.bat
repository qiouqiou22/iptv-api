@echo off
cd /d "%~dp0"
py -3.13 run_home.py %*
if errorlevel 1 echo Update failed. See the message above.
pause
