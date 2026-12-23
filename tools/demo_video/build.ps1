# build.ps1 - compile the demo video renderer and run a mode.
# Usage: powershell -File tools/demo_video/build.ps1 [--test|--preview-chrome|--preview-v2|--full] [-o out.mp4]
$ErrorActionPreference = 'Stop'

$here = $PSScriptRoot
$repo = Resolve-Path (Join-Path $here '..\..')
$env:PATH = "C:\msys64\ucrt64\bin;$env:PATH"

$buildDir = Join-Path $here 'build'
New-Item -ItemType Directory -Force -Path $buildDir | Out-Null
$exe = Join-Path $buildDir 'demo_video.exe'

Write-Host "[build] g++ -std=c++20 -O2 -> $exe"
& g++ -std=c++20 -O2 -Wall -Wextra (Join-Path $here 'main.cpp') -o $exe `
    -static-libgcc -static-libstdc++ `
    -lraylib -lopengl32 -lgdi32 -lwinmm
if ($LASTEXITCODE -ne 0) { Write-Error "compile failed ($LASTEXITCODE)"; exit 1 }

[string[]]$runArgs = @($args)
if ($runArgs.Count -eq 0) { $runArgs = @('--test') }
Push-Location $repo
try {
    New-Item -ItemType Directory -Force -Path 'docs' | Out-Null
    Write-Host "[run] demo_video $($runArgs -join ' ')"
    & $exe @runArgs
    $code = $LASTEXITCODE
} finally {
    Pop-Location
}
if ($code -ne 0) { Write-Error "demo_video failed ($code)"; exit $code }
