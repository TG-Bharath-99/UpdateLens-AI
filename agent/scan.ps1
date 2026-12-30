[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$ErrorActionPreference='Stop'
$searcher=(New-Object -ComObject Microsoft.Update.Session).CreateUpdateSearcher()
$searcher.Online=$true
$result=$searcher.Search("IsInstalled=0 and IsHidden=0")
if ($result.ResultCode -ne 2) {throw 'Incomplete WUA scan'}
$items=@(foreach($u in $result.Updates){
 $restart=$null
 try {if ($null -ne $u.InstallationBehavior.RebootBehavior) {$restart=@('Never','Required','May be required')[[int]$u.InstallationBehavior.RebootBehavior]}} catch {}
 $version=$null
 if ($u.Title -match '(?i)\bversion\s+([0-9][\w.-]*)') {$version=$Matches[1]}
 elseif ($u.Title -match '(\d+(?:\.\d+){2,})\)?$') {$version=$Matches[1]}
 $size=$null
 try {if($u.MaxDownloadSize -gt 0){$size=[long]$u.MaxDownloadSize}} catch {}
 @{
  uid=$u.Identity.UpdateID; title=$u.Title; version=$version; revision=$u.Identity.RevisionNumber
  kb=@(foreach($k in $u.KBArticleIDs){if($k -match '^\d{4,10}$'){"KB$k"}})
  categories=@(foreach($c in $u.Categories){$c.Name})
  restart=$restart; size=$size; description=$u.Description
  links=@($u.SupportUrl)+@(foreach($link in $u.MoreInfoUrls){$link})
 }
})
@{items=$items} | ConvertTo-Json -Compress -Depth 6
