
@echo off

cd /d "D:\MediCare AI\backend"

"D:\MediCare AI\backend\venv\Scripts\python.exe" manage.py generate_notifications >> "D:\MediCare AI\backend\notification_log.txt" 2>&1
