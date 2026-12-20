# Windows setup for rendering Ruvo scenes: Python 3.13 venv with bpy 5.3.1 (Blender as a module). No admin needed.
# usage (PowerShell, inside the repo folder):   powershell -ExecutionPolicy Bypass -File tools\install.ps1
$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $PSScriptRoot
Set-Location $Repo
$BpyVersion = "5.3.1"
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
}
if (-not (Test-Path .venv)) { uv venv -p 3.13 .venv }
uv pip install --python .venv\Scripts\python.exe "bpy==$BpyVersion" numpy soundfile pillow skia-python
.venv\Scripts\python.exe -c "import bpy; print('bpy', bpy.app.version_string, 'OK')"
Write-Host "Ready. Next: tools\render.ps1 (see its first lines)"
