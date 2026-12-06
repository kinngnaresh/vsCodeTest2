"""Creates the setup files. Every value inserted here is validated in app.py first."""
import base64
import os

RUT = r"""#!/bin/sh
# RUT200 setup for remote module @NAME@. Contains a private key: delete it after use.
main() {
trap '' HUP PIPE   # finish even if the SSH connection drops
IF=remote
V=10.60.@ID@
L=@LANBASE@
LAN_IP=@LAN_IP@

# This file works only on the RUT200 it was made for.
SN=$({ mnf_info --sn; mnf_info -s; mnf_info sn; cat /sys/mnf_info/serial; } 2>/dev/null | grep -oE '[0-9]{10}' | head -n 1)
if [ "$SN" != "@SERIAL@" ]; then
  echo "ERROR: this file is for the RUT200 with serial @SERIAL@. This one is ${SN:-unreadable}. Nothing was changed."
  return 1
fi
command -v wg >/dev/null || { echo "ERROR: WireGuard is missing. Update the RUT200 firmware."; return 1; }
if ip -4 route | grep "^$L.0/24" | grep -qv 'dev br-lan'; then
  echo "ERROR: the RUT200's internet connection also uses $L.x, the same as the PLC network."
  echo "Use a different hotspot or router network, then run this again."
  return 1
fi

echo "1/4 Creating the VPN tunnel..."
uci -q delete network.$IF
uci -q delete network.${IF}_vps
uci set network.$IF=interface
uci set network.$IF.proto='wireguard'
uci set network.$IF.private_key='@PRIV@'
uci set network.$IF.listen_port='51831'
uci add_list network.$IF.addresses='10.50.1.@ID@/32'
uci set network.${IF}_vps=wireguard_$IF
uci set network.${IF}_vps.description='vps'
uci set network.${IF}_vps.public_key='@SERVER@'
uci set network.${IF}_vps.endpoint_host='@ENDPOINT@'
uci set network.${IF}_vps.endpoint_port='@PORT@'
uci add_list network.${IF}_vps.allowed_ips='10.50.0.0/16'
uci set network.${IF}_vps.route_allowed_ips='1'
uci set network.${IF}_vps.persistent_keepalive='25'

echo "2/4 Adding the PLC network..."
if [ "$(uci -q get network.lan.ipaddr)" != "$LAN_IP" ]; then
  uci set network.plc=interface
  uci set network.plc.proto='static'
  uci set network.plc.device='br-lan'
  uci set network.plc.ipaddr="$LAN_IP"
  uci set network.plc.netmask='255.255.255.0'
fi
uci commit network

echo "3/4 Setting up the firewall..."
cat > /etc/remote-nat.sh <<EOF
iptables -t nat -N remote_dnat 2>/dev/null
iptables -t nat -F remote_dnat
if ! iptables -t nat -A remote_dnat -d $V.0/24 -j NETMAP --to $L.0/24 2>/dev/null; then
  i=1
  while [ \$i -le 254 ]; do
    iptables -t nat -A remote_dnat -d $V.\$i -j DNAT --to-destination $L.\$i
    i=\$((i+1))
  done
fi
iptables -t nat -C PREROUTING -i $IF -j remote_dnat 2>/dev/null || iptables -t nat -I PREROUTING -i $IF -j remote_dnat
iptables -t nat -C POSTROUTING -s 10.50.0.0/16 -o br-lan -j MASQUERADE 2>/dev/null || iptables -t nat -I POSTROUTING -s 10.50.0.0/16 -o br-lan -j MASQUERADE
EOF
grep -q remote-nat /etc/sysupgrade.conf 2>/dev/null || echo /etc/remote-nat.sh >> /etc/sysupgrade.conf
uci -q delete firewall.remote_zone
uci set firewall.remote_zone=zone
uci set firewall.remote_zone.name='remote'
uci set firewall.remote_zone.input='ACCEPT'
uci set firewall.remote_zone.output='ACCEPT'
uci set firewall.remote_zone.forward='REJECT'
uci add_list firewall.remote_zone.network="$IF"
uci set firewall.remote_lan=forwarding
uci set firewall.remote_lan.src='remote'
uci set firewall.remote_lan.dest='lan'
uci set firewall.remote_nat=include
uci set firewall.remote_nat.path='/etc/remote-nat.sh'
uci set firewall.remote_nat.reload='1'
uci commit firewall

# Let the NexGen server manage this RUT200 over the tunnel (no password needed later).
MGMT='@MGMT@'
if [ -n "$MGMT" ]; then
  mkdir -p /etc/dropbear
  touch /etc/dropbear/authorized_keys
  grep -qF "$MGMT" /etc/dropbear/authorized_keys || echo "$MGMT" >> /etc/dropbear/authorized_keys
  chmod 600 /etc/dropbear/authorized_keys
  grep -q '/etc/dropbear/authorized_keys' /etc/sysupgrade.conf 2>/dev/null || echo /etc/dropbear/authorized_keys >> /etc/sysupgrade.conf
fi
/etc/init.d/network reload
sleep 5
ifup $IF
/etc/init.d/firewall restart >/dev/null 2>&1

echo "4/4 Connecting (up to 90 seconds)..."
n=0
while [ $n -lt 45 ]; do
  t=$(wg show $IF latest-handshakes 2>/dev/null | awk '{print $2}')
  [ "${t:-0}" -gt 0 ] && break
  n=$((n+1)); sleep 2
done
if [ "${t:-0}" -gt 0 ]; then
  echo "SUCCESS: remote module @NAME@ is connected."
else
  echo "NOT CONNECTED: check that the RUT200 has internet. The settings are saved and it will keep trying."
fi
for d in @DEVICES@; do
  if ping -c 2 -W 2 $d >/dev/null 2>&1; then echo "Device $d: replies"; else echo "Device $d: no reply"; fi
done
}
main </dev/null
exit
"""

# Windows runs this part as a batch file, which asks for permission and then runs the rest in PowerShell.
BATCH = r"""<# :
@echo off
set "SELF=%~f0"
echo Click Yes when Windows asks for permission.
powershell -NoProfile -ExecutionPolicy Bypass -Command "$q=[string][char]39; Start-Process powershell -Verb RunAs -ArgumentList ('-NoProfile -NoExit -ExecutionPolicy Bypass -Command iex([IO.File]::ReadAllText(' + $q + $env:SELF.Replace($q,$q+$q) + $q + '))')"
if errorlevel 1 pause
exit /b
#>
"""

# Installs WireGuard from its official site, so winget is not needed. $safe is a folder only administrators can open.
INSTALL = r"""if (-not (Test-Path $wg)) {
    Write-Host 'Installing the secure VPN connection (about 1 minute)...'
    try {
        [Net.ServicePointManager]::SecurityProtocol = 'Tls12'
        $ProgressPreference = 'SilentlyContinue'
        $site = 'https://download.wireguard.com/windows-client/'
        $arch = switch ($env:PROCESSOR_ARCHITECTURE) { 'ARM64' { 'arm64' } 'x86' { 'x86' } default { 'amd64' } }
        $file = [regex]::Matches((Invoke-WebRequest $site -UseBasicParsing).Content, "wireguard-$arch-([0-9.]+)\.msi") |
            Sort-Object { [version]$_.Groups[1].Value } | Select-Object -Last 1 -ExpandProperty Value
        Invoke-WebRequest "$site$file" -OutFile "$safe\wireguard.msi" -UseBasicParsing
        $sign = Get-AuthenticodeSignature "$safe\wireguard.msi"
        if ($sign.Status -ne 'Valid' -or $sign.SignerCertificate.Subject -notlike 'CN=WireGuard LLC,*') { throw 'The download is not genuine.' }
        Start-Process msiexec.exe -ArgumentList "/i `"$safe\wireguard.msi`" /qn DO_NOT_LAUNCH=1" -Wait
    } catch { "$_" | Set-Content "$safe\install-error.txt" }
    Remove-Item "$safe\wireguard.msi" -ErrorAction SilentlyContinue
    if (-not (Test-Path $wg)) { throw 'The VPN connection was not installed. Check the internet and run this file again. If it still fails, contact your administrator.' }
}"""

# The PC makes its own key, which never leaves it, and asks the server for approval. Running this again keeps the key.
REGISTER = r"""$wgexe = "$env:ProgramFiles\WireGuard\wg.exe"
$keyfile = "$safe\@OWNER@.key"
if (-not (Test-Path $keyfile)) { [IO.File]::WriteAllText($keyfile, (& $wgexe genkey)) }
$public = cmd /c "`"$wgexe`" pubkey < `"$keyfile`""
if ("$public".Length -ne 44) { Remove-Item $keyfile; throw 'Could not create a key for this PC. Run this file again.' }
$private = [IO.File]::ReadAllText($keyfile).Trim()
[Net.ServicePointManager]::SecurityProtocol = 'Tls12'
$pc = @{ token = '@TOKEN@'; key = $public; serial = "$((Get-CimInstance Win32_BIOS).SerialNumber)"; name = $env:COMPUTERNAME }
try { $reply = Invoke-RestMethod '@URL@' -Method Post -Body $pc -UseBasicParsing -TimeoutSec 30 }
catch { throw "Could not register this PC. Check its internet connection, then run this file again. ($_)" }
if ($reply.error) { throw $reply.error }
Write-Host "PC number: $($reply.number)"
"""

# Removes what earlier setup files left on this PC. Reset-PC keeps one folder, so its key and approval are kept.
RESET = r"""$appDir = "$env:ProgramFiles\NexGen Support"
$siteDir = "$env:ProgramData\RemoteSite"
$savedDir = "$env:ProgramFiles\WireGuard\Data\Configurations"

function Get-Tunnels {
    $tool = "$env:ProgramFiles\WireGuard\wg.exe"
    $server = @(if (Test-Path $tool) { & $tool show all endpoints | Where-Object { $_.Contains("`t@ENDPOINT@:") } | ForEach-Object { $_.Split("`t")[0] } })
    Get-CimInstance Win32_Service -Filter "Name LIKE 'WireGuardTunnel$%'" | ForEach-Object {
        $n = $_.Name.Split('$', 2)[1]
        [pscustomobject]@{ Name = $n; Ours = $_.PathName.Contains("$appDir\") -or $_.PathName.Contains("$siteDir\") -or $n -in $server }
    }
}
function Remove-Tunnel($name) {
    if (Get-Service "WireGuardTunnel`$$name" -ErrorAction SilentlyContinue) {
        & $wg /uninstalltunnelservice $name | Out-Null
        for ($i = 0; $i -lt 15 -and (Get-Service "WireGuardTunnel`$$name" -ErrorAction SilentlyContinue); $i++) { Start-Sleep 1 }
    }
    Remove-Item -LiteralPath "$savedDir\$name.conf.dpapi", "$savedDir\$name.conf" -ErrorAction SilentlyContinue
    if (Get-Service "WireGuardTunnel`$$name" -ErrorAction SilentlyContinue) { Write-Warning "Could not remove $name. Restart this PC and run this file again." }
    else { Write-Host "Removed old connection: $name" }
}
function Reset-PC($keep) {
    Get-CimInstance Win32_Process -Filter "Name = 'powershell.exe'" |
        Where-Object { $_.ProcessId -ne $PID -and "$($_.CommandLine)".Contains("$appDir\app.ps1") } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    $old = @(Get-Tunnels | Where-Object Ours)
    foreach ($t in $old) { Remove-Tunnel $t.Name }
    if ($old) { Start-Sleep 3 }
    foreach ($line in netsh interface portproxy show v4tov4) {
        if ($line -match '^(10\.60\.\d+\.\d+)\s+(\d+)\s') {
            netsh interface portproxy delete v4tov4 listenaddress=$($Matches[1]) listenport=$($Matches[2]) | Out-Null
        }
    }
    Get-NetFirewallRule -Name 'RemoteSite-*' -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    Get-ScheduledTask -TaskName 'RemoteSite' -ErrorAction SilentlyContinue | Unregister-ScheduledTask -Confirm:$false
    foreach ($place in 'CommonDesktopDirectory', 'CommonPrograms') {
        Remove-Item "$([Environment]::GetFolderPath($place))\NexGen Support.lnk" -ErrorAction SilentlyContinue
    }
    Remove-Item "$siteDir\site-*.conf" -ErrorAction SilentlyContinue
    foreach ($folder in $appDir, $siteDir) {
        if ($folder -eq $keep) { continue }
        if (Test-Path $folder) { Remove-Item $folder -Recurse -Force -ErrorAction SilentlyContinue }
        if (Test-Path $folder) { Write-Warning "Could not delete $folder. Restart this PC and run this file again." }
    }
}"""

PC = r"""# Customer PC setup for remote module @NAME@. It can be run again on the same PC.
$ErrorActionPreference = 'Stop'
$name = 'nexgenSupport'
$wg = "$env:ProgramFiles\WireGuard\wireguard.exe"
$dir = "$env:ProgramData\RemoteSite"
$devices = @(@DEVICES@)
$ports = @(@PORTS@)

Write-Host '1/4 Checking this PC...'
New-Item -ItemType Directory -Force $dir | Out-Null
icacls $dir /inheritance:r /grant '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' | Out-Null
$safe = $dir
@INSTALL@

Write-Host '2/4 Registering this PC and creating the VPN tunnel...'
@REGISTER@
@RESET@
Reset-PC $dir
@'
[Interface]
PrivateKey = THIS-PC-KEY
Address = @ADDRESSES@

[Peer]
PublicKey = @SERVER@
Endpoint = @ENDPOINT@:@PORT@
AllowedIPs = 10.50.0.0/16
PersistentKeepalive = 25
'@.Replace('THIS-PC-KEY', $private) | Set-Content "$dir\$name.conf" -Encoding ascii
& $wg /installtunnelservice "$dir\$name.conf" | Out-Null
Start-Sleep 8

Write-Host '3/4 Forwarding PLC connections...'
Set-Service iphlpsvc -StartupType Automatic
foreach ($d in $devices) {
    $last = $d.Split('.')[-1]
    foreach ($p in $ports) {
        netsh interface portproxy add v4tov4 listenaddress=10.60.@ID@.$last listenport=$p connectaddress=$d connectport=$p | Out-Null
    }
}
New-NetFirewallRule -Name 'RemoteSite-TCP' -DisplayName 'Remote site PLC access' -Direction Inbound -Protocol TCP -LocalPort $ports -RemoteAddress 10.50.0.0/16 -Action Allow | Out-Null
New-NetFirewallRule -Name 'RemoteSite-Ping' -DisplayName 'Remote site ping' -Direction Inbound -Protocol ICMPv4 -IcmpType 8 -RemoteAddress 10.50.0.0/16 -Action Allow | Out-Null

# Forwarding can start before the tunnel after a reboot, so restart it one minute later.
$action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument '-NoProfile -Command "Restart-Service iphlpsvc -Force"'
$trigger = New-ScheduledTaskTrigger -AtStartup
$trigger.Delay = 'PT1M'
Register-ScheduledTask -TaskName 'RemoteSite' -Action $action -Trigger $trigger -User 'SYSTEM' -RunLevel Highest -Force | Out-Null
Restart-Service iphlpsvc -Force
Start-Sleep 3
foreach ($d in $devices) {
    $here = "10.60.@ID@.$($d.Split('.')[-1])"
    foreach ($p in $ports) {
        if (-not (Get-NetTCPConnection -LocalAddress $here -LocalPort $p -State Listen -ErrorAction SilentlyContinue)) {
            Write-Warning "Forwarding to $d port $p did not start. Another program may be using that port."
        }
    }
}
powercfg /change standby-timeout-ac 0

Write-Host '4/4 Checking...'
if (-not $reply.approved) {
    Write-Host "WAITING FOR APPROVAL. Send your administrator this PC number: $($reply.number)" -ForegroundColor Yellow
    Write-Host 'This PC connects by itself after they approve it.'
}
elseif (Test-Connection 10.50.0.1 -Count 4 -Quiet) { Write-Host 'SUCCESS: remote module @NAME@ is connected.' }
else { Write-Host 'NOT CONNECTED: check the internet connection. Some networks block VPNs.' }
foreach ($d in $devices) {
    $c = New-Object Net.Sockets.TcpClient
    $ok = $false
    try { $ok = $c.ConnectAsync($d, $ports[0]).Wait(3000) } catch { }
    $c.Close()
    Write-Host "PLC $d port $($ports[0]): $(if ($ok) { 'reachable' } else { 'NOT reachable' })"
}
Write-Host 'Finished. You can close this window.'
"""


ENGINEER = r"""# NexGen Support setup for @NAME@. It can be run again on the same PC.
$ErrorActionPreference = 'Stop'
$tunnel = 'nexgenSupport'
$service = "WireGuardTunnel`$$tunnel"
$wg = "$env:ProgramFiles\WireGuard\wireguard.exe"
$dir = "$env:ProgramFiles\NexGen Support"
$safe = "$dir\private"
New-Item -ItemType Directory -Force $safe | Out-Null
icacls $safe /inheritance:r /grant '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' | Out-Null

Write-Host '1/3 Checking this PC...'
@INSTALL@

Write-Host '2/3 Registering this PC and adding your connection...'
@REGISTER@
@RESET@
Reset-PC $dir
$others = Get-Service 'WireGuardTunnel$*' | Where-Object Status -eq 'Running' | ForEach-Object { $_.Name.Split('$')[1] }
if ($others) { Write-Warning "Another VPN is also connected: $($others -join ', '). Turn it off, or the two may conflict." }
@'
@CONF@'@.Replace('THIS-PC-KEY', $private) | Set-Content "$safe\$tunnel.conf" -Encoding ascii
& $wg /installtunnelservice "$safe\$tunnel.conf" | Out-Null
Start-Sleep 5
# Connect only when asked, and let the person using this PC connect without administrator rights.
Set-Service $service -StartupType Manual
$rights = (sc.exe sdshow $service | Where-Object { $_ }) -join ''
sc.exe sdset $service ($rights -replace '^D:', 'D:(A;;RPWP;;;IU)') | Out-Null

Write-Host '3/3 Adding the NexGen Support app...'
@'
@APP@'@ | Set-Content "$dir\app.ps1" -Encoding ascii
Set-Content "$dir\pc.txt" $reply.number -Encoding ascii
[IO.File]::WriteAllBytes("$dir\logo.ico", [Convert]::FromBase64String('@ICON@'))
[IO.File]::WriteAllBytes("$dir\logo.png", [Convert]::FromBase64String('@LOGO@'))
foreach ($place in 'CommonDesktopDirectory', 'CommonPrograms') {
    $link = (New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath($place))\NexGen Support.lnk")
    $link.TargetPath = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
    $link.Arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$dir\app.ps1`""
    $link.WindowStyle = 7
    $link.IconLocation = "$dir\logo.ico"
    $link.Save()
}
if (-not $reply.approved) {
    Write-Host "WAITING FOR APPROVAL. Send your administrator this PC number: $($reply.number)" -ForegroundColor Yellow
    Write-Host 'After they approve it, open NexGen Support on the desktop.'
}
elseif (Test-Connection 10.50.0.1 -Count 5 -Quiet) { Write-Host 'SUCCESS: you are connected. Open NexGen Support on the desktop.' }
else { Write-Host 'INSTALLED, but not connected yet. Try a phone hotspot, because some networks block VPNs.' }
"""

APP = r"""Add-Type -AssemblyName System.Windows.Forms, System.Drawing, System.ServiceProcess
[Windows.Forms.Application]::EnableVisualStyles()
$name = 'WireGuardTunnel$nexgenSupport'
$script:test = $null
$script:since = Get-Date 0
$script:up = $false

function Get-State {
    try { (Get-Service -Name $name -ErrorAction Stop).Status.ToString() } catch { 'Missing' }
}

function New-Button($text, $left, $width, $color) {
    $b = New-Object Windows.Forms.Button
    $b.Text = $text; $b.Left = $left; $b.Top = 130; $b.Width = $width; $b.Height = 42
    $b.FlatStyle = 'Flat'; $b.FlatAppearance.BorderSize = 0
    $b.Tag = $color; $b.ForeColor = 'White'
    $form.Controls.Add($b)
    $b
}

$form = New-Object Windows.Forms.Form
$form.Text = 'NexGen Online Supporting Tool'
$form.ClientSize = '380,216'
$form.FormBorderStyle = 'FixedSingle'
$form.MaximizeBox = $false
$form.StartPosition = 'CenterScreen'
$form.BackColor = 'White'
$form.Font = New-Object Drawing.Font('Segoe UI', 10)
$form.Icon = New-Object Drawing.Icon("$PSScriptRoot\logo.ico")
$image = New-Object Windows.Forms.PictureBox
$image.Left = 20; $image.Top = 16; $image.SizeMode = 'AutoSize'
$image.Image = [Drawing.Image]::FromFile("$PSScriptRoot\logo.png")
$form.Controls.Add($image)
$title = New-Object Windows.Forms.Label
$title.Text = 'Online Supporting Tool'; $title.Left = 140; $title.Top = 18; $title.AutoSize = $true
$title.Font = New-Object Drawing.Font('Segoe UI Semibold', 13)
$form.Controls.Add($title)
$status = New-Object Windows.Forms.Label
$status.Left = 18; $status.Top = 68; $status.Width = 345; $status.Height = 56
$form.Controls.Add($status)
$number = New-Object Windows.Forms.TextBox       # a text box, so the number can be copied
$number.Text = "PC number: $(Get-Content "$PSScriptRoot\pc.txt" -ErrorAction SilentlyContinue)"
$number.ReadOnly = $true; $number.TabStop = $false; $number.BorderStyle = 'None'; $number.BackColor = 'White'; $number.ForeColor = '#5c6b7a'
$number.Left = 20; $number.Top = 184; $number.Width = 340
$form.Controls.Add($number)
$toggle = New-Button 'Connect' 20 130 '#0b5cad'
$site = New-Button 'Choose remote module' 162 198 '#17212b'

function Update-Window {
    $state = Get-State
    if ($state -eq 'Running') {
        $seconds = ((Get-Date) - $script:since).TotalSeconds
        if ($script:test) {                        # is the server answering?
            if ($script:task.IsCompleted -or $seconds -gt 4) {
                $script:up = $script:test.Connected
                $script:test.Close(); $script:test = $null
            }
        } elseif (-not $script:up -or $seconds -gt 8) {
            $script:since = Get-Date
            $script:test = New-Object Net.Sockets.TcpClient
            $script:task = $script:test.ConnectAsync('10.50.0.1', 8080)
        }
    } else { $script:up = $false }
    $site.Enabled = $script:up
    $toggle.Enabled = $state -in 'Running', 'Stopped'
    foreach ($b in $toggle, $site) { $b.BackColor = if ($b.Enabled) { $b.Tag } else { '#d9e0e7' } }
    $toggle.Text = if ($state -eq 'Running') { 'Disconnect' } else { 'Connect' }
    if ($script:up) { $status.Text = 'Connected'; $status.ForeColor = '#16803c' }
    elseif ($state -eq 'Running') { $status.Text = 'Connecting... If this takes over a minute, ask your administrator to approve this PC, or try a phone hotspot.'; $status.ForeColor = '#8a5a00' }
    elseif ($state -eq 'Missing') { $status.Text = 'Not set up. Run the setup file again.'; $status.ForeColor = '#b42318' }
    else { $status.Text = 'Not connected'; $status.ForeColor = '#5c6b7a' }
}

$toggle.Add_Click({
    try {
        $service = New-Object ServiceProcess.ServiceController($name)
        if ($service.Status -eq 'Running') { $service.Stop() } else { $service.Start() }
    } catch { [void][Windows.Forms.MessageBox]::Show($_.Exception.Message, 'NexGen Support') }
    Update-Window
})
$site.Add_Click({ Start-Process 'http://10.50.0.1:8080/my' })
$timer = New-Object Windows.Forms.Timer
$timer.Interval = 1000
$timer.Add_Tick({ Update-Window })
$timer.Start()
Update-Window
[void]$form.ShowDialog()
"""


CLEANUP = r"""# Removes everything the setup files added to this PC. Contains no keys or passwords.
$wg = "$env:ProgramFiles\WireGuard\wireguard.exe"
@RESET@

Write-Host 'This removes NexGen Support and its remote connections from this PC.'
Write-Host 'If you are working on this PC through one of them, you will be disconnected.' -ForegroundColor Yellow
if ((Read-Host 'Type Y and press Enter to continue') -ne 'Y') { Write-Host 'Cancelled. Nothing was changed.'; return }

Reset-PC

# Older connections were added by hand in WireGuard, where they look the same as any other VPN when they are off. So ask about each one.
$others = @(Get-Tunnels | ForEach-Object Name) +
    @(Get-ChildItem $savedDir -ErrorAction SilentlyContinue | ForEach-Object { $_.Name -replace '\.conf(\.dpapi)?$' }) | Sort-Object -Unique
foreach ($name in $others) {
    Write-Host "Another VPN connection was found: $name. It may not belong to NexGen." -ForegroundColor Yellow
    if ((Read-Host 'Type Y to remove it, or press Enter to keep it') -eq 'Y') { Remove-Tunnel $name } else { Write-Host "Kept: $name" }
}
Write-Host 'Finished. To use this PC again, run its setup file and have the new PC number approved.'
"""


def fill(text, **values):
    for key, value in values.items():
        text = text.replace(f"@{key}@", str(value))
    return text


def split(text):
    return [x for x in (text or "").split(", ") if x]


def rut_script(s, priv, server, endpoint, port, mgmt=""):
    return fill(RUT, NAME=s["name"], SERIAL=s["serial"], ID=s["id"], LANBASE=s["lan"].rsplit(".", 1)[0], LAN_IP=s["lan_ip"],
                PRIV=priv, SERVER=server, ENDPOINT=endpoint, PORT=port, MGMT=mgmt, DEVICES=" ".join(split(s["devices"])))


def rut_opc_script(mid, plc_endpoint, nodes, ingest_url, token, machine_name, period):
    """uci commands that make a RUT200 read a PLC over OPC UA and push the values to NexGen.
    nodes is a list of (tag_name, opc_node). All values are validated in app.py (no quotes or newlines)."""
    name = f"nexgen_{mid}"
    q = lambda v: "'" + str(v) + "'"
    out = ["#!/bin/sh",
           f"# NexGen: collect machine {machine_name} over OPC UA and send it to the server.",
           "# Review every line. These settings follow documented RutOS structure; some option",
           "# names vary by firmware - use 'Check the RUT' to compare before you apply.",
           "",
           "# Remove any earlier NexGen config for this machine (safe to re-run).",
           f"uci -q delete opcua_client.{name}",
           f"uci -q delete data_sender.{name}_in",
           f"uci -q delete data_sender.{name}",
           "",
           "# OPC UA client: connect to the PLC on the RUT's own LAN.",
           f"uci set opcua_client.{name}=server",
           f"uci set opcua_client.{name}.enabled=1",
           f"uci set opcua_client.{name}.url={q(plc_endpoint)}",
           f"uci set opcua_client.{name}.timeout=5000",
           f"uci set opcua_client.{name}.security=None"]
    for tname, node in nodes:
        out.append(f"uci add_list opcua_client.{name}.node={q(node)}   # {tname}")
    out += ["",
            "# Data to Server: read those OPC values and POST them to NexGen over the tunnel.",
            f"uci set data_sender.{name}_in=input",
            f"uci set data_sender.{name}_in.name={q(name + '_in')}",
            f"uci set data_sender.{name}_in.plugin=opcua",
            f"uci set data_sender.{name}_in.opcua_server={q(name)}",
            f"uci set data_sender.{name}_in.period={q(period)}",
            f"uci set data_sender.{name}_in.buffer=1",
            "",
            f"uci set data_sender.{name}=sender",
            f"uci set data_sender.{name}.name={q(name)}",
            f"uci set data_sender.{name}.enabled=1",
            f"uci set data_sender.{name}.input={q(name + '_in')}",
            f"uci set data_sender.{name}.plugin=http",
            f"uci set data_sender.{name}.http_url={q(ingest_url)}",
            f"uci set data_sender.{name}.http_method=POST",
            "uci set data_sender.%s.http_content_type='application/json'" % name,
            f"uci set data_sender.{name}.format=json",
            f"uci set data_sender.{name}.json_token={q(token)}",
            f"uci set data_sender.{name}.json_machine={q(machine_name)}",
            "",
            "# Save and restart the services.",
            "uci commit opcua_client",
            "uci commit data_sender",
            "/etc/init.d/opcua_client restart 2>/dev/null || true",
            "/etc/init.d/data_sender restart 2>/dev/null || true",
            "echo NEXGEN_OPC_DONE"]
    return "\n".join(out)


def register(owner, domain, token):
    return fill(REGISTER, OWNER=owner, URL=f"https://{domain}/register", TOKEN=token)


def pc_script(s, server, endpoint, port, domain, token):
    devices = split(s["devices"])
    addresses = [f"10.50.1.{s['id']}/32"] + [f"10.60.{s['id']}.{d.split('.')[-1]}/32" for d in devices]
    text = fill(BATCH + PC, INSTALL=INSTALL, RESET=RESET, REGISTER=register(f"module-{s['id']}", domain, token),
                NAME=s["name"], ID=s["id"], SERVER=server, ENDPOINT=endpoint, PORT=port,
                ADDRESSES=", ".join(addresses), DEVICES=", ".join(f"'{d}'" for d in devices),
                PORTS=", ".join(split(s["ports"])))
    return text.replace("\n", "\r\n")


def engineer_setup(e, ips, server, endpoint, port, domain, token):
    """One file that installs WireGuard, this engineer's connection and the NexGen Support app."""
    def data(name):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), name), "rb") as f:
            return base64.b64encode(f.read()).decode()

    allowed = ", ".join(["10.50.0.1/32", "10.60.0.0/16", *(f"{ip}/32" for ip in ips)])
    conf = (f"[Interface]\nPrivateKey = THIS-PC-KEY\nAddress = 10.50.2.{e['id']}/32\n\n"
            f"[Peer]\nPublicKey = {server}\nEndpoint = {endpoint}:{port}\n"
            f"AllowedIPs = {allowed}\nPersistentKeepalive = 25\n")
    text = fill(BATCH + ENGINEER, INSTALL=INSTALL, RESET=RESET, REGISTER=register(f"engineer-{e['id']}", domain, token), ENDPOINT=endpoint,
                NAME=e["name"], CONF=conf, APP=APP, ICON=data("logo.ico"), LOGO=data("logo.png"))
    return text.replace("\n", "\r\n")


def cleanup_script(endpoint):
    return fill(BATCH + CLEANUP, RESET=RESET, ENDPOINT=endpoint).replace("\n", "\r\n")
