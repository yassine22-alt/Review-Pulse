@echo off
rem Prepares the demonstration office in data\demo (docs/GETTING_STARTED.md). With the local model running (Ollama).
rem The French part takes a few minutes; the US set about 20 more. Safe to run again: what is done is kept.
cd /d "%~dp0.."
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
set REVIEWPULSE_LABEL_LLM=0
.venv\Scripts\python.exe scripts\prepare_demo.py %*
echo.
echo To start the demonstration:  .venv\Scripts\python.exe -m reviewpulse.cli serve --data data\demo
