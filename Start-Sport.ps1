param(
    [ValidateRange(1024, 65535)][int]$WebPort = 5173,
    [ValidateRange(1024, 65535)][int]$ApiPort = 8000
)

$ErrorActionPreference = 'Stop'
$backend = Join-Path $PSScriptRoot 'backend'
$frontend = Join-Path $PSScriptRoot 'frontend'
$windowsHost = $env:OS -eq 'Windows_NT'
$process = $null

function Invoke-Checked($Command, [string[]]$Arguments) {
    & $Command @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Command exited with code $LASTEXITCODE."
    }
}

if ($WebPort -eq $ApiPort) { throw 'WebPort and ApiPort must differ.' }
$node = Get-Command node -ErrorAction SilentlyContinue
$npmName = if ($windowsHost) { 'npm.cmd' } else { 'npm' }
$npm = Get-Command $npmName -ErrorAction SilentlyContinue
if (-not $node -or -not $npm) { throw 'Install Node.js 24 LTS from https://nodejs.org and reopen PowerShell.' }
$nodeVersion = [version](& $node.Source -p 'process.versions.node')
if ($nodeVersion.Major -lt 24) { throw 'Install Node.js 24 LTS and reopen PowerShell.' }

function Test-CompatiblePython($Command, [string[]]$Arguments) {
    # A Windows launcher can be installed even when its requested Python is missing.
    $ErrorActionPreference = 'Continue'
    $PSNativeCommandUseErrorActionPreference = $false
    & $Command @Arguments -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>$null | Out-Null
    return $LASTEXITCODE -eq 0
}

$venv = Join-Path $backend '.venv'
$python = Join-Path $venv $(if ($windowsHost) { 'Scripts/python.exe' } else { 'bin/python' })
if (-not (Test-Path $python)) {
    $basePython = $null
    $pythonArgs = @()
    $launcher = Get-Command py -CommandType Application -ErrorAction SilentlyContinue
    if ($windowsHost -and $launcher) {
        foreach ($selector in @('-3.11', '-3')) {
            if (Test-CompatiblePython $launcher.Source @($selector)) {
                $basePython = $launcher.Source
                $pythonArgs = @($selector)
                break
            }
        }
    }
    if (-not $basePython) {
        foreach ($candidate in Get-Command python, python3 -CommandType Application -All -ErrorAction SilentlyContinue) {
            if ($windowsHost -and $candidate.Source -match '[\\/]Microsoft[\\/]WindowsApps[\\/](python|python3)\.exe$') { continue }
            if (Test-CompatiblePython $candidate.Source @()) {
                $basePython = $candidate.Source
                break
            }
        }
    }
    if (-not $basePython) {
        throw 'Python 3.11 or newer was not found. Install Python from https://www.python.org/downloads/, enable Add Python to PATH, then reopen PowerShell and run Start-Sport.ps1 again.'
    }
    Invoke-Checked $basePython ($pythonArgs + @('-m', 'venv', $venv))
}
if (-not (Test-CompatiblePython $python @())) {
    throw 'The existing backend/.venv cannot run Python 3.11 or newer. Rename backend/.venv and run Start-Sport.ps1 again.'
}

foreach ($port in @($WebPort, $ApiPort)) {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $port)
    try { $listener.Start() }
    catch { throw "Port $port is in use. Choose another with -WebPort or -ApiPort." }
    finally { $listener.Stop() }
}

$reportToken = $env:GITHUB_TOKEN
Push-Location $backend
try {
    $env:GITHUB_TOKEN = $null
    Write-Host 'Checking Python dependencies...'
    Invoke-Checked $python @('-m', 'pip', 'install', '--disable-pip-version-check', '-r', 'requirements.txt')
    $state = Join-Path $backend '.sport-local'
    New-Item -ItemType Directory -Path $state -Force | Out-Null
    $env:DATABASE_URL = 'sqlite:///./.sport-local/sport.db'
    $env:API_PROXY_TARGET = "http://127.0.0.1:$ApiPort"
    $env:ENABLE_DEMO_SEED = '1'
    $keyPath = Join-Path $state 'demo-password.txt'
    if (-not (Test-Path $keyPath)) {
        if (Test-Path (Join-Path $state 'sport.db')) {
            throw 'Restore backend/.sport-local/demo-password.txt for the existing local database.'
        }
        $key = & $python -c 'from secrets import token_hex; print(token_hex(8))'
        if ($LASTEXITCODE -ne 0 -or -not $key) { throw 'Could not generate a local demo password.' }
        Set-Content -Path $keyPath -Value $key -Encoding ASCII
    }
    $env:DEMO_PASSWORD = (Get-Content -Raw $keyPath).Trim()
    Write-Host 'Preparing the local database...'
    Invoke-Checked $python @('-m', 'alembic', 'upgrade', 'head')
    Invoke-Checked $python @('-m', 'app.seed')

    Set-Location $frontend
    Write-Host 'Installing frontend dependencies...'
    Invoke-Checked $npm.Source @('ci')
    Write-Host 'Starting the backend...'
    $env:GITHUB_TOKEN = $reportToken
    $process = Start-Process -FilePath $python -WorkingDirectory $backend -PassThru -NoNewWindow `
        -ArgumentList @('-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', "$ApiPort") `
        -RedirectStandardOutput (Join-Path $state 'backend.log') `
        -RedirectStandardError (Join-Path $state 'backend-error.log')
    $env:GITHUB_TOKEN = $null

    $ready = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        if ($process.HasExited) { break }
        try {
            $health = Invoke-RestMethod -Uri "$env:API_PROXY_TARGET/api/health" -TimeoutSec 2
            if ($health.status -eq 'ok') { $ready = $true; break }
        } catch { Start-Sleep -Seconds 1 }
    }
    if (-not $ready) {
        Get-Content (Join-Path $state 'backend-error.log') -Tail 20
        throw 'The backend did not start.'
    }

    Write-Host "Open http://127.0.0.1:$WebPort"
    Write-Host 'Demo accounts: student1@example.test, admin@example.test, coach@example.test'
    Write-Host 'In a separate PowerShell window in the project folder, run Get-Content .\backend\.sport-local\demo-password.txt'
    Write-Host 'Press Ctrl+C to stop.'
    Invoke-Checked $node.Source @('node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--port', "$WebPort", '--strictPort')
} finally {
    $env:GITHUB_TOKEN = $reportToken
    if ($process -and -not $process.HasExited) { Stop-Process -Id $process.Id -ErrorAction SilentlyContinue }
    Pop-Location
}
