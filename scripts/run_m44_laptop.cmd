@echo off
rem The long laptop half of docs\progress\M44: the checklist benchmark with qwen2.5:7b, checks on, then checks off.
rem About 2.5 hours for each half (an estimate from earlier runs). A half that has finished is skipped, so you can run
rem this again after stopping it. A half that was stopped starts again from its first line.
rem
rem   scripts\run_m44_laptop.cmd          run what is not done yet
rem   scripts\run_m44_laptop.cmd check    only check that everything needed is there
setlocal
cd /d "%~dp0.."
set PY=.venv\Scripts\python.exe
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
set REVIEWPULSE_LABEL_LLM=0
set REVIEWPULSE_EVIDENCE=off
set REVIEWPULSE_PREPARE=off
rem the local model only: nothing is sent to an online model
set REVIEWPULSE_LLM=
set REVIEWPULSE_FALLBACK=
set REVIEWPULSE_GROUNDING=
set REVIEWPULSE_ROUNDTRIP=

if not exist %PY% (echo Python environment not found: %PY% & exit /b 1)
ollama list 2>nul | findstr /c:"qwen2.5:7b" >nul
if errorlevel 1 (echo Ollama is not running or qwen2.5:7b is not installed. Start Ollama, then run this again. & exit /b 1)
for %%F in (us_allentown_irc_checklist.md us_berkeley_floor_plan_checklist.pdf us_bloomfield_residential_checklist.pdf us_stpete_residential_checklist.pdf) do (
    if not exist data\real_docs\%%F (echo Missing checklist: data\real_docs\%%F & exit /b 1)
)
if /i "%~1"=="check" (echo Everything needed is there. & exit /b 0)

echo Keep the laptop plugged in and this window open. Closing the window stops the run.
if exist reports\m44\7b_on\rows.jsonl (echo Checks on: already finished, skipped.) else (
    echo Checks on: started %time%
    %PY% -u scripts\checklist_benchmark.py --out reports\m44\7b_on
    if errorlevel 1 (echo Checks on failed. & exit /b 1)
)
set REVIEWPULSE_GROUNDING=off
set REVIEWPULSE_ROUNDTRIP=off
if exist reports\m44\7b_off\rows.jsonl (echo Checks off: already finished, skipped.) else (
    echo Checks off: started %time%
    %PY% -u scripts\checklist_benchmark.py --out reports\m44\7b_off
    if errorlevel 1 (echo Checks off failed. & exit /b 1)
)
echo Both halves are finished. The reports are in reports\m44.
