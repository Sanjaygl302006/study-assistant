@echo off
cd /d "%~dp0backend"
if exist "C:\Users\ASUS\AppData\Local\Python\bin\python.exe" (
    "C:\Users\ASUS\AppData\Local\Python\bin\python.exe" -m uvicorn main:app --reload
) else (
    python -m uvicorn main:app --reload
)
pause
