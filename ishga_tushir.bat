@echo off
cd /d "%~dp0"
if not exist .env (
  copy .env.namuna .env >nul
  notepad .env
)
if not exist venv\ok (
  py -3 -m venv venv || goto xato
  venv\Scripts\python -m pip install -r requirements.txt || goto xato
  echo ok>venv\ok
)
start http://localhost:8000
venv\Scripts\python server.py
pause
exit /b
:xato
echo Ornatishda xato. Python 3.11 yoki yangiroq kerak.
pause
