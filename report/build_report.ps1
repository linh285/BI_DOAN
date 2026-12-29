param([string]$Engine = "tectonic", [switch]$Offline)
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    New-Item -ItemType Directory -Force -Path build | Out-Null
    $root = Split-Path -Parent $PSScriptRoot
    $dashboard = Join-Path $root "powerbi/NYC_Taxi.pdf"
    if (Test-Path -LiteralPath $dashboard) {
        Copy-Item -LiteralPath $dashboard -Destination "images/NYC_Taxi.pdf"
    }
    $tool = Get-Command $Engine -ErrorAction Stop
    if ($tool.Name -match "xelatex") {
        for ($pass = 0; $pass -lt 3; $pass++) {
            & $tool.Source -interaction=nonstopmode -halt-on-error -output-directory=build main.tex
            if ($LASTEXITCODE -ne 0) { throw "LaTeX compilation failed." }
        }
    } else {
        $flags = @("--keep-logs", "--keep-intermediates", "--outdir", "build")
        if ($Offline) { $flags += "--only-cached" }
        & $tool.Source @flags main.tex
        if ($LASTEXITCODE -ne 0) { throw "Tectonic compilation failed." }
    }
    $output = Join-Path $root "main.pdf"
    Copy-Item -LiteralPath "build/main.pdf" -Destination $output
    Write-Output $output
} finally { Pop-Location }
