# Manual launch only. Never expose the local control port through the tunnel.
Set-Location -LiteralPath $PSScriptRoot
$python = (Get-Command python.exe -ErrorAction Stop).Source
$cloud = (Get-Command cloudflared.exe -ErrorAction Stop).Source
$listeners = @(Get-NetTCPConnection -LocalPort 8765,8766 -State Listen -ErrorAction SilentlyContinue)
if ($listeners.Count -eq 0) {
    Start-Process -FilePath $python -ArgumentList 'web_server.py' -WindowStyle Hidden
} elseif ($listeners.Count -ne 2 -or $listeners[0].OwningProcess -ne $listeners[1].OwningProcess) {
    throw 'Check ports 8765 and 8766 before launching.'
}
Start-Sleep -Seconds 2
$existing = Get-CimInstance Win32_Process -Filter "Name='cloudflared.exe'" | Where-Object { $_.CommandLine -match 'rokbot-auto-web' }
if (-not $existing) {
    $page = Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8765/ -ErrorAction Stop
    if ($page.Content -notmatch '<title>RokBot') { throw 'Unexpected origin' }
    Start-Process -FilePath $cloud -ArgumentList 'tunnel','--config','auto-tunnel.yml','run','rokbot-auto-web' -WindowStyle Hidden
}
Write-Output 'Local http://127.0.0.1:8765/  Public https://auto.hoantienmuasam.net/'
