@echo off
rem The test of requirements that can be read on their own (docs/progress/M52): old and new splitter on six documents.
rem About 30 minutes on this laptop (one scanned document to read by OCR, one with tables on 106 pages). No model server needed.
rem Safe to stop and run again: the tables already read are kept. When it ends, tell me; do not open the key_ files.
cd /d "%~dp0.."
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
set REVIEWPULSE_LABEL_LLM=0
.venv\Scripts\python.exe scripts\m52_split.py reports\m52
echo.
echo Done: reports\m52\summary.json
