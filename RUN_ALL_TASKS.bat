@echo off
setlocal
python -m pip install -r requirements.txt
python task_01_research_step.py
if errorlevel 1 exit /b 1
python task_02_personalised_email_drafts.py
if errorlevel 1 exit /b 1
python task_04_mock_crm_logging.py
if errorlevel 1 exit /b 1
echo.
echo All tasks completed. To open the approval UI, run:
echo python task_03_approval_ui.py
pause
