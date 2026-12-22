$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "frontend"
$BotDir = Join-Path $RootDir "telegram_bot"

$BackendPython = if (Test-Path "$BackendDir\.venv\Scripts\python.exe") { "$BackendDir\.venv\Scripts\python.exe" } else { "python" }
$BotPython = if (Test-Path "$BotDir\.venv\Scripts\python.exe") { "$BotDir\.venv\Scripts\python.exe" } else { "python" }
$NpmCmd = if (Get-Command "npm.cmd" -ErrorAction SilentlyContinue) { "npm.cmd" } else { "npm" }

$Jobs = @()

try {
    Write-Host "Starting Django backend on http://127.0.0.1:8000 ..."
    $Jobs += Start-Process -FilePath $BackendPython -ArgumentList "manage.py", "runserver", "127.0.0.1:8000" -WorkingDirectory $BackendDir -NoNewWindow -PassThru

    Write-Host "Starting React frontend on http://localhost:5173 ..."
    $Jobs += Start-Process -FilePath $NpmCmd -ArgumentList "run", "dev" -WorkingDirectory $FrontendDir -NoNewWindow -PassThru

    if (Test-Path "$BotDir\.env") {
        Write-Host "Starting Telegram bot..."
        $Jobs += Start-Process -FilePath $BotPython -ArgumentList "bot.py" -WorkingDirectory $BotDir -NoNewWindow -PassThru
    } else {
        Write-Host "Telegram bot skipped (create telegram_bot\.env to enable)."
    }

    Write-Host "Press Ctrl+C to stop all services."
    while ($true) {
        $alive = $Jobs | Where-Object { $_ -and !$_.HasExited }
        if (-not $alive) { break }
        Start-Sleep -Seconds 1
    }
}
finally {
    Write-Host "`nStopping AASTU Thrifts services..."
    foreach ($proc in $Jobs) {
        if ($proc -and !$proc.HasExited) {
            Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
        }
    }
}
