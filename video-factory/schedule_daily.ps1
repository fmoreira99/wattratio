<#
.SYNOPSIS
    WattRatio Video Studio — Daily Automated Production & Publishing Runner / Task Scheduler Helper.

.EXAMPLES
    # Run one automated build + dry-run publish now:
    .\schedule_daily.ps1 -RunNow -DryRun

    # Run one automated build + live publish via API de difusion:
    .\schedule_daily.ps1 -RunNow -Publish

    # Register a Windows Scheduled Task running daily at 08:30 AM:
    .\schedule_daily.ps1 -InstallTask -Time "08:30" -Publish

    # Remove the Windows Scheduled Task:
    .\schedule_daily.ps1 -UninstallTask
#>

param(
    [switch]$RunNow,
    [switch]$InstallTask,
    [switch]$UninstallTask,
    [switch]$Publish,
    [switch]$DryRun,
    [string]$Time = "08:30",
    [string]$TaskName = "WattRatio_Video_Studio_Daily",
    [string]$Provider = "difusion_api"
)

$ErrorActionPreference = "Stop"
$StudioDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$LogDir = Join-Path $StudioDir "output\logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

if ($UninstallTask) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "[WattRatio] Scheduled task '$TaskName' removed." -ForegroundColor Yellow
    exit 0
}

if ($InstallTask) {
    $ScriptPath = $MyInvocation.MyCommand.Path
    $TaskArgs = "-NoProfile -ExecutionPolicy Bypass -File `"$ScriptPath`" -RunNow -Provider $Provider"
    if ($Publish) { $TaskArgs += " -Publish" }
    if ($DryRun) { $TaskArgs += " -DryRun" }

    $Action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $TaskArgs -WorkingDirectory $StudioDir
    $Trigger = New-ScheduledTaskTrigger -Daily -At $Time
    $Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

    Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Force | Out-Null
    Write-Host "[WattRatio] Installed daily Windows Task '$TaskName' at $Time." -ForegroundColor Green
    Write-Host "            Command: powershell.exe $TaskArgs"
    exit 0
}

if ($RunNow -or (-not $InstallTask -and -not $UninstallTask)) {
    $Stamp = Get-Date -Format "yyyy-MM-dd_HH-mm-ss"
    $LogFile = Join-Path $LogDir "run_$Stamp.log"

    $PyArgs = @("run_pipeline.py", "--all", "--extract-previews")
    if ($Publish) {
        $PyArgs += @("--publish", "--provider", $Provider)
    }
    if ($DryRun) {
        $PyArgs += "--dry-run"
    }

    Write-Host "[WattRatio] Starting pipeline run -> Logging to $LogFile" -ForegroundColor Cyan
    Push-Location $StudioDir
    try {
        & python @PyArgs 2>&1 | Tee-Object -FilePath $LogFile
        $ExitCode = $LASTEXITCODE
    } finally {
        Pop-Location
    }

    if ($ExitCode -ne 0) {
        Write-Host "[WattRatio] Pipeline failed with exit code $ExitCode" -ForegroundColor Red
        exit $ExitCode
    }
    Write-Host "[WattRatio] Pipeline completed successfully!" -ForegroundColor Green
}
