@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv
if errorlevel 1 goto failed
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install -r requirements.txt || goto failed
"%PY%" manage.py migrate || goto failed
"%PY%" manage.py shell -c "from user.models import User; import sys; sys.exit(0 if User.objects.filter(is_manager=True).exists() else 1)"
if errorlevel 1 "%PY%" manage.py createmanager
if errorlevel 1 goto failed
echo Open http://127.0.0.1:8000/ after the server starts.
"%PY%" manage.py runserver 127.0.0.1:8000 --noreload
exit /b
:failed
echo Setup did not finish. Check the error above and see README.md.
pause
