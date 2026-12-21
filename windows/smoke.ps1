# Only run on a disposable CI account, never on a user's existing installation.
$ErrorActionPreference = 'Stop'
if ($env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted') { throw 'Use a fresh GitHub-hosted Windows runner.' }
$root = Join-Path $env:LOCALAPPDATA 'Programs\VAPTForge'
$db = Join-Path $env:LOCALAPPDATA 'VAPTForge\private\forge.vf4'
if ((Test-Path $root) -or (Test-Path $db)) { throw 'Unexpected existing installation or data' }
function Test-VaptForgeDesktop([string]$path) {
    $process = Start-Process -FilePath $path -ArgumentList '--no-browser' -PassThru
    try {
        for ($i=0; $i -lt 40; $i++) {
            if ($process.HasExited) { throw "VAPTForge exited early with $($process.ExitCode)" }
            try {
                $state = Invoke-RestMethod 'http://127.0.0.1:8765/api/health' -TimeoutSec 2
                if ($state.ok) { break }
            } catch {}
            Start-Sleep -Seconds 1
        }
        if (!$state.ok) { throw 'No healthy database' }
        $url = 'http://127.0.0.1:8765/api'
        $status = Invoke-RestMethod "$url/status"
        $action = if ($status.exists) { 'unlock' } else { 'initialize' }
        $headers = @{ 'X-Forge' = 'local' }
        $payload = @{password=$pass; confirm=$pass} | ConvertTo-Json
        $session = Invoke-RestMethod "$url/$action" -Method Post -Headers $headers -Body $payload -ContentType 'application/json'
        $headers['X-Session'] = $session.token
        $list = Invoke-RestMethod "$url/read" -Method Post -Headers $headers -Body '{}' -ContentType 'application/json'
        if (!$list.revision) { throw 'Vault check failed' }
        if ($action -eq 'initialize') {
            $create = @{ actor = 'CI'; name = 'QA'; scope = 'Offline'; revision = $list.revision } | ConvertTo-Json
            Invoke-RestMethod "$url/create" -Method Post -Headers $headers -Body $create -ContentType 'application/json' | Out-Null
            $list = Invoke-RestMethod "$url/read" -Method Post -Headers $headers -Body '{}' -ContentType 'application/json'
        }
        if ($list.workspace.name -ne 'QA' -or !$list.workspace.analytics) { throw 'Missing v5 workspace' }
        $query = @{ project = 'QA'; revision = $list.revision } | ConvertTo-Json
        $result = Invoke-RestMethod "$url/verify" -Method Post -Headers $headers -Body $query -ContentType 'application/json'
        if (!$result.ok -or $result.entries -lt 1) { throw 'Integrity check failed' }
        $page = Invoke-WebRequest 'http://127.0.0.1:8765/'
        if ($page.Content -notmatch 'VAPTForge') { throw 'Dashboard unavailable' }
    } finally {
        if (!$process.HasExited) { $process.Kill(); $process.WaitForExit() }
    }
}
$pass = "Aa7!" + [guid]::NewGuid().ToString()
Expand-Archive downloads/VAPTForge-Windows.zip -DestinationPath "$env:RUNNER_TEMP\Portable test"
Test-VaptForgeDesktop "$env:RUNNER_TEMP\Portable test\VAPTForge\VAPTForge.exe"
$installer = Start-Process 'downloads\VAPTForge-Setup-x64.exe' -ArgumentList '/S' -Wait -PassThru
if ($installer.ExitCode -ne 0) { throw 'Installation failed' }
Test-VaptForgeDesktop "$root\VAPTForge.exe"
$uninstaller = Start-Process "$root\Uninstall.exe" -ArgumentList '/S' -Wait -PassThru
if ($uninstaller.ExitCode -ne 0 -or (Test-Path "$root\VAPTForge.exe") -or !(Test-Path $db)) { throw 'Uninstall or data retention failed' }
