@echo off
rem Part 1 of the test on Moroccan documents (docs/progress/M51). The documents already split are read from the cache;
rem the seismic code may take 10 minutes or more. Run it whenever you like: scripts\run_m51_split_laptop.cmd
cd /d "%~dp0.."
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
set REVIEWPULSE_LABEL_LLM=0
.venv\Scripts\python.exe scripts\morocco_split.py data\real_docs\morocco reports\m51
echo.
echo Done. The samples to read are in reports\m51
