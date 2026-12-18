$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
# Use x64 Python on Windows on Arm too. Unicorn has no Windows Arm64 wheel.
$version = '0.12.13'
$sha256 = 'a86c9dc7bad9b03f388583b7187c05fe9951c2e0d392217e8fd43d97787f6ec2'
$work = Join-Path $PSScriptRoot '.work'
$tools = Join-Path $work 'tools\windows-x86_64'
$uv = Join-Path $tools "uv-$version\uv.exe"
New-Item -ItemType Directory -Force -Path $tools | Out-Null
$env:TMP = $env:TEMP = $env:TMPDIR = $work
if (!(Test-Path -LiteralPath $uv -PathType Leaf)) {
    $stage = Join-Path $tools "download-$PID"
    New-Item -ItemType Directory -Path $stage | Out-Null
    try {
        Write-Host "Downloading uv $version"
        $zip = Join-Path $stage 'uv.zip'
        $url = "https://github.com/astral-sh/uv/releases/download/$version/uv-x86_64-pc-windows-msvc.zip"
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $zip
        $hash = [Security.Cryptography.SHA256]::Create().ComputeHash([IO.File]::ReadAllBytes($zip))
        if ([BitConverter]::ToString($hash).Replace('-', '') -ne $sha256) {
            throw 'uv archive checksum mismatch'
        }
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        [IO.Compression.ZipFile]::ExtractToDirectory($zip, $stage)
        New-Item -ItemType Directory -Force -Path (Split-Path $uv) | Out-Null
        Move-Item -LiteralPath (Join-Path $stage 'uv.exe') -Destination $uv
    } finally {
        Remove-Item -LiteralPath $stage -Recurse -Force
    }
}

$env:UV_PYTHON_INSTALL_DIR = Join-Path $tools 'python'
$env:UV_PYTHON_INSTALL_REGISTRY = '0'
$env:UV_PYTHON_BIN_DIR = Join-Path $tools 'bin'
$env:UV_CACHE_DIR = Join-Path $tools 'cache'
$env:UV_PROJECT_ENVIRONMENT = Join-Path $tools 'venv'
if ($args.Count -eq 0 -or ($args.Count -eq 1 -and $args[0] -eq '--gui')) {
    & $uv run --project $PSScriptRoot --locked --managed-python --python 3.12 --no-build --no-dev python "$PSScriptRoot\build_gui.py" $uv
    exit $LASTEXITCODE
}
$options = @()
if ($args -contains '--generate-only' -or $args -contains '--help' -or $args -contains '-h') {
    $options += '--no-dev'
}
& $uv run --project $PSScriptRoot --locked --managed-python --python 3.12 --no-build @options python "$PSScriptRoot\build.py" @args
exit $LASTEXITCODE
