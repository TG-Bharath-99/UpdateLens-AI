param([switch]$Remove)
$ErrorActionPreference='Stop'
$name='UpdateLens AI collector'
if ($Remove) {
 Unregister-ScheduledTask -TaskName $name -Confirm:$false
 exit
}
$action=New-ScheduledTaskAction -Execute 'powershell.exe' -WorkingDirectory $PSScriptRoot -Argument ('-NoProfile -WindowStyle Hidden -File "' + $PSScriptRoot + '\start.ps1" -Native -NoBrowser')
$user=[Security.Principal.WindowsIdentity]::GetCurrent().Name
$trigger=New-ScheduledTaskTrigger -AtLogOn -User $user
$options=New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero)
Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -User $user -Settings $options -RunLevel Limited
