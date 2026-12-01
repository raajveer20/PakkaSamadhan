# Launch PakkaSamadhan Backend (port 8000) and Frontend (port 5173) together
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

$backend = Start-Process -FilePath "$root\backend\.venv\Scripts\uvicorn.exe" `
  -ArgumentList "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
  -WorkingDirectory "$root\backend" `
  -PassThru

$frontend = Start-Process -FilePath "npm.cmd" `
  -ArgumentList "run", "dev" `
  -WorkingDirectory "$root\frontend" `
  -PassThru

Write-Host "PakkaSamadhan Backend  PID $($backend.Id): http://127.0.0.1:8000 (docs: /docs)"
Write-Host "PakkaSamadhan Frontend PID $($frontend.Id): http://localhost:5173"
Write-Host "Press Ctrl+C or close windows to stop."
Wait-Process -Id $backend.Id, $frontend.Id

