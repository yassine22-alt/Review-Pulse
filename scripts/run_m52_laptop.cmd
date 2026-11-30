@echo off
rem The test of requirements that can be read on their own (docs/progress/M52): old and new splitter on six documents.
rem The first five documents take about 30 minutes; the scanned one (CASA) comes last and is much slower: each page is
rem printed as it is read. No model server needed. Safe to stop and run again: tables and scanned pages are kept.
rem When it ends, tell me; do not open the key_ files.
cd /d "%~dp0.."
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
set REVIEWPULSE_LABEL_LLM=0
.venv\Scripts\python.exe scripts\m52_split.py reports\m52
echo.
echo Done: reports\m52\summary.json
