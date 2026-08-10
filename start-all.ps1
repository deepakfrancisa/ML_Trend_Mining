# Launches Django, the FastAPI ML service, and the Next.js frontend, each in
# its own window. Close the windows (or Ctrl+C in each) to stop them.

$root = $PSScriptRoot
$nodeDir = "C:\Users\deepa\AppData\Local\Programs\node-portable\node-v22.14.0-win-x64"

Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$root\backend'; ..\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000"
)

Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$root\ml-service'; ..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001"
)

Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "`$env:Path += ';$nodeDir'; cd '$root\frontend'; npm run dev"
)

Write-Host "Started Django (8000), FastAPI ml-service (8001), and Next.js (3000) in separate windows."
Write-Host "Once ready, open http://localhost:3000"
