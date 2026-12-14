$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$apiPath = Join-Path $projectRoot "AI\api"
$apiMain = Join-Path $apiPath "main.py"
$apiUrl = "http://127.0.0.1:8000"
$apiHealthUrl = "$apiUrl/health"
$apiOpenApiUrl = "$apiUrl/openapi.json"
$apiStartupTimeout = [TimeSpan]::FromSeconds(90)

if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    Write-Error "Python launcher 'py' was not found. Install Python or add the launcher to PATH."
    exit 1
}

if (-not (Get-Command dotnet -ErrorAction SilentlyContinue)) {
    Write-Error "'dotnet' was not found. Install the .NET SDK or add it to PATH."
    exit 1
}

# Resolve a Python interpreter that can actually import the pinned AI stack.
# An activated but incomplete .venv must not shadow a working system Python.
$pythonCandidates = [Collections.Generic.List[string]]::new()
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"
if (Test-Path -LiteralPath $venvPython -PathType Leaf) {
    $pythonCandidates.Add($venvPython)
}

$launcherPython = & py -3.13 -c "import sys; print(sys.executable)" 2>$null
if ($LASTEXITCODE -eq 0 -and -not [string]::IsNullOrWhiteSpace($launcherPython)) {
    $pythonCandidates.Add(($launcherPython | Select-Object -First 1).Trim())
}

$pathPython = Get-Command python -ErrorAction SilentlyContinue
if ($pathPython) {
    $pythonCandidates.Add($pathPython.Source)
}

$apiPython = $null
foreach ($candidate in $pythonCandidates | Select-Object -Unique) {
    $previousErrorActionPreference = $ErrorActionPreference
    try {
        # Windows PowerShell promotes native stderr to an error record when the
        # script-wide preference is Stop. A rejected candidate is expected here.
        $ErrorActionPreference = "SilentlyContinue"
        & $candidate -c "import fastapi, uvicorn, joblib, sklearn, pydantic; assert sklearn.__version__ == '1.6.1'" 2>$null
        $candidateExitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $previousErrorActionPreference
    }
    if ($candidateExitCode -eq 0) {
        $apiPython = $candidate
        break
    }
}

if (-not $apiPython) {
    Write-Error "No compatible Python interpreter was found. Install AI/api/requirements.txt with Python 3.13 (scikit-learn 1.6.1). The current .venv may be incomplete."
    exit 1
}

if (-not (Test-Path -LiteralPath $apiMain -PathType Leaf)) {
    Write-Error "FastAPI entry point was not found: $apiMain"
    exit 1
}

function Test-SmartRentalAiApi {
    try {
        $health = Invoke-RestMethod -Uri $apiHealthUrl -TimeoutSec 3
        $openApi = Invoke-RestMethod -Uri $apiOpenApiUrl -TimeoutSec 3
        $routeNames = @($openApi.paths.PSObject.Properties.Name)
        return (
            $openApi.info.title -eq "SmartRental AI Search API" -and
            $routeNames -contains "/health" -and
            $routeNames -contains "/parse-search" -and
            $routeNames -contains "/recommend/{user_id}" -and
            $health.search -eq "ready" -and
            $health.status -in @("ok", "degraded")
        )
    }
    catch {
        return $false
    }
}

function Wait-SmartRentalAiApi {
    param(
        [TimeSpan]$Timeout,
        [Diagnostics.Process]$Process
    )

    $timer = [Diagnostics.Stopwatch]::StartNew()
    while ($timer.Elapsed -lt $Timeout) {
        if (Test-SmartRentalAiApi) {
            return $true
        }

        if ($Process -and $Process.HasExited) {
            return $false
        }

        # Polling drives readiness; this interval only avoids a busy loop.
        Start-Sleep -Milliseconds 500
    }

    return $false
}

function Get-Port8000Listeners {
    return @(Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue)
}

function Get-ListenerDescription {
    param($Listeners)

    $descriptions = foreach ($listener in @($Listeners)) {
        $ownerProcess = Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)" -ErrorAction SilentlyContinue
        if ($ownerProcess) {
            "PID $($listener.OwningProcess) ($($ownerProcess.Name)): $($ownerProcess.CommandLine)"
        }
        else {
            "PID $($listener.OwningProcess)"
        }
    }

    return ($descriptions -join "; ")
}

# Serialize the port check and process start so concurrent script launches cannot
# both observe a free port and create duplicate FastAPI instances.
$startupMutex = [Threading.Mutex]::new($false, "Local\SmartRental.Dev.FastApi.Startup")
$ownsStartupMutex = $false
$startupError = $null

try {
    try {
        $ownsStartupMutex = $startupMutex.WaitOne([TimeSpan]::FromSeconds(120))
    }
    catch [Threading.AbandonedMutexException] {
        $ownsStartupMutex = $true
    }

    if (-not $ownsStartupMutex) {
        $startupError = "Timed out waiting for another SmartRental startup check to finish."
    }
    else {
        $listeners = @(Get-Port8000Listeners)
        if (@($listeners).Count -gt 0) {
            if (Test-SmartRentalAiApi) {
                Write-Host "SmartRental FastAPI is already ready at $apiUrl; reusing it."
            }
            else {
                $owner = Get-ListenerDescription $listeners
                $startupError = "Port 8000 is already in use by a process that is not a ready SmartRental FastAPI. It was not stopped. Owner: $owner"
            }
        }
        else {
            # Launch Python directly. This avoids PowerShell parsing '#' in the
            # project path and records startup failures that would otherwise be hidden.
            $apiLogDirectory = Join-Path ([IO.Path]::GetTempPath()) "SmartRental"
            New-Item -ItemType Directory -Force -Path $apiLogDirectory | Out-Null
            $apiOutputLog = Join-Path $apiLogDirectory "fastapi-startup.out.log"
            $apiErrorLog = Join-Path $apiLogDirectory "fastapi-startup.error.log"
            try {
                $apiProcess = Start-Process `
                    -FilePath $apiPython `
                    -ArgumentList @("-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000") `
                    -WorkingDirectory $apiPath `
                    -RedirectStandardOutput $apiOutputLog `
                    -RedirectStandardError $apiErrorLog `
                    -WindowStyle Hidden `
                    -PassThru
                Write-Host "Started FastAPI with $apiPython; polling /health for readiness..."

                if (Wait-SmartRentalAiApi -Timeout $apiStartupTimeout -Process $apiProcess) {
                    Write-Host "SmartRental FastAPI is ready at $apiUrl."
                }
                else {
                    $errorTail = if (Test-Path -LiteralPath $apiErrorLog) {
                        (Get-Content -LiteralPath $apiErrorLog -Tail 20 -ErrorAction SilentlyContinue) -join [Environment]::NewLine
                    }
                    else { "" }
                    $processStatus = if ($apiProcess.HasExited) {
                        " Process exited with code $($apiProcess.ExitCode)."
                    }
                    else { "" }
                    $logHint = " Startup log: $apiErrorLog"
                    if ($errorTail) {
                        $logHint += [Environment]::NewLine + $errorTail
                    }
                    $listeners = @(Get-Port8000Listeners)
                    if (@($listeners).Count -gt 0) {
                        $owner = Get-ListenerDescription $listeners
                        $startupError = "FastAPI did not become ready within $($apiStartupTimeout.TotalSeconds) seconds. Port 8000 owner: $owner.$processStatus$logHint"
                    }
                    else {
                        $startupError = "FastAPI did not become ready, and no process is listening on port 8000.$processStatus$logHint"
                    }
                }
            }
            catch {
                $startupError = "Could not start FastAPI: $($_.Exception.Message)"
            }
        }
    }
}
finally {
    if ($ownsStartupMutex) {
        $startupMutex.ReleaseMutex()
    }
    $startupMutex.Dispose()
}

if ($startupError) {
    Write-Error $startupError
    exit 1
}

Write-Host "Starting SmartRental ASP.NET Core in this terminal from $projectRoot ..."
Set-Location -LiteralPath $projectRoot
& dotnet run
exit $LASTEXITCODE
