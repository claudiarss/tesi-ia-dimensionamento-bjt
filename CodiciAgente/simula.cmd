@echo off
rem Lancia simula.py con il Python della tesi. Uso: .\simula.cmd OBIETTIVO SEME RB1 RB2 RC RE CB CC CE
"%~dp0..\CodiciSimulazioni\.venv\Scripts\python.exe" "%~dp0simula.py" %*
