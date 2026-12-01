param([string]$Version, [int]$TimeoutSec = 180, [string]$Script = "run_test.py")
# Usage: .\run_qgis.ps1 -Version "QGIS 4.4.0"   (folder name under C:\Program Files)
# Starts QGIS with a throw-away profile in %TEMP%, runs run_test.py, prints the JSON report.
$Here = $PSScriptRoot
$PluginSrc = (Resolve-Path "$Here\..\..").Path
$S = Join-Path $env:TEMP "pal_integration"
$tag = $Version -replace '[^0-9.]',''
$root = "$S\profiles_$tag"
if (Test-Path $root) { Remove-Item -Recurse -Force $root }
$plugins = "$root\profiles\default\python\plugins"
New-Item -ItemType Directory -Force $plugins | Out-Null
Copy-Item -Recurse "$Here\pal_dummy" $plugins
$dst = "$plugins\plugin_action_locator"
New-Item -ItemType Directory -Force $dst | Out-Null
Get-ChildItem $PluginSrc -Exclude ".git","__pycache__","dist","tests",".github" | Copy-Item -Destination $dst -Recurse
$out = "$S\result_$tag.json"
if (Test-Path $out) { Remove-Item $out }
$env:PAL_OUT = $out
$bat = Get-ChildItem "C:\Program Files\$Version\bin\qgis*.bat" | Where-Object { $_.Name -notmatch 'designer|process' } | Select-Object -First 1
$p = Start-Process -FilePath "cmd.exe" -ArgumentList "/c `"`"$($bat.FullName)`" --profiles-path `"$root`" --noversioncheck --nologo --skipbadlayers --code `"$Here\$Script`"`"" -PassThru
$sw = [Diagnostics.Stopwatch]::StartNew()
while (-not (Test-Path $out) -and $sw.Elapsed.TotalSeconds -lt $TimeoutSec) { Start-Sleep -Milliseconds 500 }
Start-Sleep 1
if (Test-Path $out) { Get-Content $out -Raw -Encoding utf8 } else { "TIMEOUT for $Version" }
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match "profiles_$tag" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
# Close only the QGIS instance started with the throw-away profile.

