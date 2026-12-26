# Installe LibreHardwareMonitor (gratuit) pour lire la temperature de la carte mere, ou le retire.
param([string]$Action, [string]$Cle, [string]$Port, [string]$Compte)
$ErrorActionPreference = 'Stop'
$tache = 'Panneau - temperatures'
function Fin($texte) { Write-Host ''; Write-Host $texte; Write-Host ''; Read-Host 'Appuie sur Entree pour fermer'; exit }
function Trouver {
  $dossiers = @("$env:ProgramFiles\WinGet\Packages", "$env:LOCALAPPDATA\Microsoft\WinGet\Packages")
  Get-ChildItem $dossiers -Filter 'LibreHardwareMonitor*' -Directory -ErrorAction SilentlyContinue |
    ForEach-Object { Get-ChildItem $_.FullName -Filter 'LibreHardwareMonitor.exe' -Recurse -ErrorAction SilentlyContinue } | Select-Object -First 1
}
function Arreter { Get-Process LibreHardwareMonitor -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep 1 }
try {
  if ($Action -eq 'retirer') {
    Unregister-ScheduledTask -TaskName $tache -Confirm:$false -ErrorAction SilentlyContinue
    Get-NetFirewallRule -DisplayName $tache -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    Arreter
    winget uninstall -e --id LibreHardwareMonitor.LibreHardwareMonitor --accept-source-agreements
    $r = Read-Host 'Retirer aussi le pilote PawnIO ? Reponds non si un autre logiciel l''utilise, comme FanControl (o/n)'
    if ($r -eq 'o') { winget uninstall -e --id namazso.PawnIO --accept-source-agreements }
    Fin 'C''est retire. Le panneau continue de marcher, sans la carte mere.'
  }
  Write-Host 'Installation de LibreHardwareMonitor et de son pilote PawnIO...'
  if (-not (Trouver)) {
    winget install -e --id LibreHardwareMonitor.LibreHardwareMonitor --source winget --scope machine --accept-source-agreements --accept-package-agreements
  }
  $exe = Trouver
  if (-not $exe) { Fin 'L''installation n''a pas marche. Fais une capture de cette fenetre et envoie-la a Claude.' }
  Arreter
  $config = [IO.Path]::ChangeExtension($exe.FullName, '.config')
  $doc = New-Object Xml.XmlDocument
  if (Test-Path $config) { try { $doc.Load($config) } catch { $doc = New-Object Xml.XmlDocument } }
  if (-not $doc.SelectSingleNode('/configuration/appSettings')) { $doc.LoadXml('<configuration><appSettings /></configuration>') }
  $app = $doc.SelectSingleNode('/configuration/appSettings')
  $reglages = @{ listenerIp = '127.0.0.1'; listenerPort = $Port; authenticationEnabled = 'true'; authenticationUserName = 'panneau'; authenticationPassword = $Cle
                 runWebServerMenuItem = 'true'; startMinMenuItem = 'true'; minTrayMenuItem = 'true'; minCloseMenuItem = 'true'; TemperatureUnit = '0' }
  foreach ($k in $reglages.Keys) {
    $n = $app.SelectSingleNode("add[@key='$k']")
    if (-not $n) { $n = $doc.CreateElement('add'); $n.SetAttribute('key', $k); [void]$app.AppendChild($n) }
    $n.SetAttribute('value', [string]$reglages[$k])
  }
  $doc.Save($config)
  $a = New-ScheduledTaskAction -Execute $exe.FullName -WorkingDirectory $exe.DirectoryName
  $d = New-ScheduledTaskTrigger -AtLogOn -User $Compte
  $p = New-ScheduledTaskPrincipal -UserId $Compte -LogonType Interactive -RunLevel Highest
  $s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero)
  Register-ScheduledTask -TaskName $tache -Action $a -Trigger $d -Principal $p -Settings $s -Force | Out-Null
  # la version 0.9.6 ecoute sur tout le reseau : on ferme cette porte, le panneau passe par l'interieur du PC
  Get-NetFirewallRule -DisplayName $tache -ErrorAction SilentlyContinue | Remove-NetFirewallRule
  New-NetFirewallRule -DisplayName $tache -Direction Inbound -Protocol TCP -LocalPort $Port -Action Block -Profile Any | Out-Null
  Start-ScheduledTask -TaskName $tache
  Fin 'C''EST INSTALLE. La carte mere apparait sur le telephone en moins d''une minute.'
} catch { Fin ('ERREUR : ' + $_.Exception.Message + '  Fais une capture de cette fenetre et envoie-la a Claude.') }
