<#
.SYNOPSIS
    PE1 Android ARM64 release/debug build & minimal APK inspection helper.
.DESCRIPTION
    Offline/local build and signature verification only; never launches emulators or touches devices.
    Set $env:ANDROID_TOOLCHAIN (or pass -ToolchainRoot) and signing env vars from scripts/env.example.ps1.
    Example:
      pwsh -NoProfile -ExecutionPolicy Bypass -File "./scripts/build_android_apk.ps1" -RepoRoot "../parasite-eve-pc"
      pwsh -NoProfile -ExecutionPolicy Bypass -File "./scripts/build_android_apk.ps1" -BuildType Debug -UseWrapper
#>
param(
    [ValidateSet("Release", "Debug")][string]$BuildType = "Release",
    [string]$ToolchainRoot = $env:ANDROID_TOOLCHAIN,
    [string]$RepoRoot = $(if ($env:PE1_REPO_ROOT) { $env:PE1_REPO_ROOT } else { Join-Path $PSScriptRoot "..\parasite-eve-pc" }),
    [string]$DistDir = $(Join-Path $PSScriptRoot "..\dist\android"),
    [string]$OutName = "PE1cn-Android-arm64.apk",
    [string]$VerifyScript = "",
    [switch]$UseWrapper,
    [switch]$SkipVerify
)
$ErrorActionPreference = "Stop"

if (-not $ToolchainRoot) {
    throw "Please pass -ToolchainRoot or set `$env:ANDROID_TOOLCHAIN (see scripts/env.example.ps1)."
}

$jdk = Get-ChildItem "$ToolchainRoot\jdk*" -Directory -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $jdk) { throw "JDK not found under $ToolchainRoot" }
$env:JAVA_HOME = $jdk.FullName
$env:ANDROID_HOME = Join-Path $ToolchainRoot "sdk"
$env:ANDROID_SDK_ROOT = $env:ANDROID_HOME
$env:GRADLE_USER_HOME = Join-Path $ToolchainRoot "gradle_cache"

$gradleBin = Join-Path $ToolchainRoot "gradle-8.7\bin"
$cmakeBin = Get-ChildItem "$ToolchainRoot\cmake\*\bin" -Directory -ErrorAction SilentlyContinue | Select-Object -First 1
$extraPath = @("$($env:JAVA_HOME)\bin", $gradleBin)
if ($cmakeBin) { $extraPath += $cmakeBin.FullName }
$env:PATH = ($extraPath -join ";") + ";$env:PATH"

$androidDir = Join-Path $RepoRoot "android"
if (-not (Test-Path $androidDir)) { throw "Android dir not found: $androidDir" }

Write-Host "JAVA_HOME        = $env:JAVA_HOME"
Write-Host "ANDROID_HOME     = $env:ANDROID_HOME"
Write-Host "GRADLE_USER_HOME = $env:GRADLE_USER_HOME"
Write-Host "RepoRoot         = $RepoRoot"
Write-Host "BuildType        = $BuildType"

$task = ":app:assemble$BuildType"
Push-Location $androidDir
try {
    if ($UseWrapper) {
        & .\gradlew.bat $task --no-daemon --console=plain
    } else {
        & gradle $task --no-daemon --console=plain
    }
    if ($LASTEXITCODE -ne 0) { throw "Gradle build failed with exit code $LASTEXITCODE" }
} finally {
    Pop-Location
}

$sub = $BuildType.ToLowerInvariant()
$builtApk = Get-ChildItem (Join-Path $androidDir "app\build\outputs\apk\$sub") -Filter "*.apk" | Select-Object -First 1
if (-not $builtApk) { throw "Built APK not found under app\build\outputs\apk\$sub" }

New-Item -ItemType Directory -Force $DistDir | Out-Null
$outApk = Join-Path $DistDir $OutName
if (Test-Path $outApk) { Remove-Item -Force $outApk }
try {
    # Prefer hard link to avoid extra SSD writes
    New-Item -ItemType HardLink -Path $outApk -Target $builtApk.FullName | Out-Null
    Write-Host "HardLinked APK -> $outApk" -ForegroundColor Green
} catch {
    Copy-Item -Force $builtApk.FullName $outApk
    Write-Host "Copied APK -> $outApk" -ForegroundColor Yellow
}

if (-not $SkipVerify) {
    if ($VerifyScript -and (Test-Path $VerifyScript)) {
        & $VerifyScript -ApkPath $outApk -ToolchainRoot $ToolchainRoot
    }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [System.IO.Compression.ZipFile]::OpenRead((Resolve-Path $outApk).Path)
    try {
        Write-Host "=== Extra Check: arm64-v8a .so & bundled assets ===" -ForegroundColor Cyan
        $zip.Entries | Where-Object {
            $_.FullName -like "lib/arm64-v8a/*.so" -or
            $_.FullName -like "assets/fonts/*" -or
            $_.FullName -like "assets/discs/*"
        } | ForEach-Object {
            $stored = if ($_.Length -eq $_.CompressedLength) { "STORED" } else { "DEFLATED" }
            "{0,-48} {1,12:N0} B  [{2}]" -f $_.FullName, $_.Length, $stored
        }
    } finally {
        $zip.Dispose()
    }
}

Write-Host "=== DONE: $outApk ($('{0:N2}' -f ((Get-Item $outApk).Length / 1MB)) MB) ===" -ForegroundColor Cyan
