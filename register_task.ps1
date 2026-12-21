# TEMPLATE: registers a weekly Task Scheduler task that launches one alert popup.
# Edit the parameters (or create the task by hand in Task Scheduler) and run it yourself:
#   .\register_task.ps1 -Alert overtime -DayOfWeek Friday -Time 16:00
# The task is filed in the \Alerts\ folder of Task Scheduler Library, next to the manual alerts.
# Remove it later with:  Unregister-ScheduledTask -TaskName 'Alert - overtime' -TaskPath '\Alerts\' -Confirm:$false
param(
    [string]$Alert = 'overtime',
    [string]$TaskName = "Alert - $Alert",
    [string]$ExePath = (Join-Path $PSScriptRoot 'dist\Alerts.exe'),
    [string]$DayOfWeek = 'Friday',
    [string]$Time = '16:00'
)
$ErrorActionPreference = 'Stop'

if (-not (Test-Path $ExePath)) { throw "Not found: $ExePath (run build_exe.ps1 first)" }

$action = New-ScheduledTaskAction -Execute $ExePath -Argument $Alert
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $DayOfWeek -At $Time

# A popup needs your desktop, so the task must run in your logged-on session.
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive

$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew `
    -ExecutionTimeLimit (New-TimeSpan -Hours 12)

Register-ScheduledTask -TaskName $TaskName -TaskPath '\Alerts\' -Action $action -Trigger $trigger `
    -Principal $principal -Settings $settings -Force | Out-Null
Write-Host "Registered '\Alerts\$TaskName': $Alert, $DayOfWeek at $Time -> $ExePath"
