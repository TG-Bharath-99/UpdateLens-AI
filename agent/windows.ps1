[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$ErrorActionPreference='Stop'
$data=@{}
try {
 $devices=Get-CimInstance Win32_PnPSignedDriver
 $versions=@{}
 foreach($d in $devices){
  if($d.DeviceName -and $d.DriverVersion){$versions[$d.DeviceName]=$d.DriverVersion}
 }
 if($versions.Count){$data.drivers=$versions; $data.driverSource='CIM'}
} catch {}
if(!$data.drivers){
 try {
  $classes=Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\*\*' -ErrorAction SilentlyContinue
  $versions=@{}
  foreach($item in $classes){
   if($item.DriverDesc -and $item.DriverVersion){
    $versions[$item.DriverDesc]=$item.DriverVersion
   }
  }
  if($versions.Count){$data.drivers=$versions; $data.driverSource='Registry'}
 } catch {}
}
try {
 $b=Get-CimInstance -Namespace root/wmi -ClassName BatteryStatus | Select-Object -First 1
 if($b.Discharging -and $b.DischargeRate -gt 0 -and $b.DischargeRate -lt 250000){$data.watts=$b.DischargeRate/1000}
 $data.charging=$b.Charging
} catch {}
try {
 $e=Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-Diagnostics-Performance/Operational';Id=100} -MaxEvents 1
 $xml=[xml]$e.ToXml()
 $ms=($xml.Event.EventData.Data | Where-Object Name -eq BootTime).'#text'
 if($ms){$data.boot=$ms/1000}
} catch {}
try {
 $s=(New-Object -ComObject Microsoft.Update.Session).CreateUpdateSearcher()
 $n=[Math]::Min(200,$s.GetTotalHistoryCount())
 $data.updates=@(if($n){foreach($u in $s.QueryHistory(0,$n)){
  if($u.Operation -eq 1 -and $u.ResultCode -eq 2){
   @{uid=$u.UpdateIdentity.UpdateID; title=$u.Title; time=([DateTimeOffset][datetime]::SpecifyKind($u.Date,'Utc')).ToUnixTimeSeconds()}
  }
 }})
 $data.source='WUA'
} catch {
 try {
  $events=Get-WinEvent -FilterHashtable @{LogName='System';ProviderName='Microsoft-Windows-WindowsUpdateClient';Id=19} -MaxEvents 200
  $data.updates=@(foreach($e in $events){@{title=$e.Properties[0].Value;time=([DateTimeOffset]$e.TimeCreated).ToUnixTimeSeconds()}})
  $data.source='Event 19'
 } catch {}
}
$data | ConvertTo-Json -Depth 5 -Compress

