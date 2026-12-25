<#
.SYNOPSIS
    Stage CJK fonts, ui_zh.tsv, and optional disc images into Android assets using NTFS hard links.
.DESCRIPTION
    Never modifies or deletes original files. -Clean only removes assets/fonts and assets/discs links.
    Example:
      # Stage fonts & UI translation table only
      pwsh -NoProfile -ExecutionPolicy Bypass -File "./scripts/link_android_assets.ps1" -FontsSrcDir "../fonts" -AssetsDir "../parasite-eve-pc/android/app/src/main/assets"
      # Stage fonts + user-supplied CHD discs (do not bundle HD background pack)
      pwsh -NoProfile -ExecutionPolicy Bypass -File "./scripts/link_android_assets.ps1" -DiscFiles "./discs/disc1.chd","./discs/disc2.chd" -ComputeSha1
      # Clean staged hard links
      pwsh -NoProfile -ExecutionPolicy Bypass -File "./scripts/link_android_assets.ps1" -Clean
#>
param(
    [string]$FontsSrcDir = $(Join-Path $PSScriptRoot "..\parasite-eve-pc\fonts"),
    [string]$AssetsDir = $(Join-Path $PSScriptRoot "..\parasite-eve-pc\android\app\src\main\assets"),
    [string[]]$DiscFiles = @(),
    [switch]$IncludeCue,
    [switch]$ComputeSha1,
    [switch]$Clean
)
$ErrorActionPreference = "Stop"

$fontsDst = Join-Path $AssetsDir "fonts"
$discsDst = Join-Path $AssetsDir "discs"

if ($Clean) {
    foreach ($d in @($fontsDst, $discsDst)) {
        if (Test-Path $d) {
            Remove-Item -Recurse -Force $d
            Write-Host "Removed asset folder (hardlinks only, originals untouched): $d"
        }
    }
    return
}

function Link-File([string]$Src, [string]$Dst) {
    if (-not (Test-Path $Src)) { throw "Source file not found: $Src" }
    $parent = Split-Path -Parent $Dst
    if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Force $parent | Out-Null }
    if (Test-Path $Dst) { Remove-Item -Force $Dst }
    New-Item -ItemType HardLink -Path $Dst -Target (Resolve-Path $Src).Path | Out-Null
    Write-Host "HardLink: $Dst -> $Src" -ForegroundColor Green
}

$manifestItems = @()

# 1. Fonts and UI translation table
foreach ($name in @("ui_cjk.ttf", "ui_pixel.ttf", "ui_zh.tsv")) {
    $src = Join-Path $FontsSrcDir $name
    $dst = Join-Path $fontsDst $name
    Link-File $src $dst
    $info = Get-Item $src
    $entry = [ordered]@{
        path = "fonts/$name"
        size = $info.Length
    }
    if ($ComputeSha1) {
        $entry.sha1 = (Get-FileHash -Algorithm SHA1 $src).Hash.ToLowerInvariant()
    }
    $manifestItems += $entry
}

# 2. Optional disc images (supply your own legal copies; HD pack is excluded)
if ($DiscFiles.Count -gt 0) {
    foreach ($src in $DiscFiles) {
        if (-not (Test-Path $src)) { throw "Disc file not found: $src" }
        $name = Split-Path -Leaf $src
        $dst = Join-Path $discsDst $name
        Link-File $src $dst
        $info = Get-Item $src
        $entry = [ordered]@{
            path = "discs/$name"
            size = $info.Length
        }
        if ($ComputeSha1) {
            Write-Host "Hashing $name ..."
            $entry.sha1 = (Get-FileHash -Algorithm SHA1 $src).Hash.ToLowerInvariant()
        }
        $manifestItems += $entry

        if ($IncludeCue -and $name.ToLowerInvariant().EndsWith(".bin")) {
            $cueName = [System.IO.Path]::ChangeExtension($name, ".cue")
            $cuePath = Join-Path $discsDst $cueName
            $cueContent = "FILE `"$name`" BINARY`r`n  TRACK 01 MODE2/2352`r`n    INDEX 01 00:00:00`r`n"
            [System.IO.File]::WriteAllText($cuePath, $cueContent, [System.Text.Encoding]::ASCII)
            Write-Host "Generated CUE: $cuePath" -ForegroundColor Cyan
            $cueInfo = Get-Item $cuePath
            $cueEntry = [ordered]@{
                path = "discs/$cueName"
                size = $cueInfo.Length
            }
            if ($ComputeSha1) {
                $cueEntry.sha1 = (Get-FileHash -Algorithm SHA1 $cuePath).Hash.ToLowerInvariant()
            }
            $manifestItems += $cueEntry
        }
    }
}

# 3. Write manifest.json for first-launch verification & incremental updates
$manifestPath = Join-Path $AssetsDir "pe1_assets_manifest.json"
$manifest = [ordered]@{
    version = 1
    generated_at = (Get-Date).ToString("s")
    files = $manifestItems
}
$json = $manifest | ConvertTo-Json -Depth 4
[System.IO.File]::WriteAllText($manifestPath, $json, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "Wrote manifest: $manifestPath ($($manifestItems.Count) entries)" -ForegroundColor Cyan
