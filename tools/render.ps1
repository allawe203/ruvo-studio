# Render a frame range of a scene on Windows. Same output as tools/render.sh (skips frames already done).
# usage: powershell -ExecutionPolicy Bypass -File tools\render.ps1 <scene_script> <start> <end_inclusive> <out_dir> [width height samples]
# env:   $env:RUVO_THREADS = "6"   cap CPU threads        $env:RUVO_JPEG = "1"  write JPEG (smaller, for upload)
param([string]$Scene, [int]$Start, [int]$End, [string]$Out, [int]$W = 1280, [int]$H = 720, [int]$Samples = 10)
$Repo = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path $Scene)) { $Scene = Join-Path $Repo $Scene }
$Py = Join-Path $Repo ".venv\Scripts\python.exe"
New-Item -ItemType Directory -Force -Path $Out | Out-Null
$Out = (Resolve-Path $Out).Path   # absolute, so Blender writes into this folder and done frames are skipped
$ext = if ($env:RUVO_JPEG -eq "1") { "jpg" } else { "png" }
$f = $Start
while ($f -le $End) {
    if (Test-Path (Join-Path $Out ("f{0:D4}.$ext" -f $f))) { $f++; continue }
    $s = $f
    while ($f -le $End -and -not (Test-Path (Join-Path $Out ("f{0:D4}.$ext" -f $f)))) { $f++ }
    Write-Host "rendering $s..$($f-1) -> $Out"
    & $Py (Join-Path $Repo "tools\run_scene.py") $Scene $Out $s $f $W $H $Samples 2>&1 | Select-String -Pattern "^FRAME|Error|Traceback"
}
Write-Host "done"
