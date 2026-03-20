@echo off
cd /d "%~dp0\advanced"

start "Serveur Annuaire" cmd /k python run_server.py
timeout /t 2 /nobreak >nul

start "Client Annuaire" cmd /k python run_client.py
timeout /t 2 /nobreak >nul

start "Web Annuaire" cmd /k python run_web.py