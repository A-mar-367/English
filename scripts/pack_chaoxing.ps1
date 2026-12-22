<#
.SYNOPSIS
    生成《前端框架应用开发》超星作业洁净提交压缩包（自动排除密钥、依赖与运行产物）。

.EXAMPLE
    pwsh -NoProfile -File .\scripts\pack_chaoxing.ps1 -Seq 01 -StudentId 2024000001 -Name 张三
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^\d{1,3}$')]
    [string]$Seq,

    [Parameter(Mandatory = $true)]
    [ValidateLength(4, 24)]
    [string]$StudentId,

    [Parameter(Mandatory = $true)]
    [ValidateLength(1, 20)]
    [string]$Name,

    [string]$ProjectName = '拾词听写',
    [string]$OutDir = ''
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if ([string]::IsNullOrWhiteSpace($OutDir)) {
    $OutDir = Split-Path $repoRoot -Parent
}
if (-not (Test-Path -LiteralPath $OutDir)) {
    New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
}

$paddedSeq = $Seq.PadLeft(2, '0')
$archiveBase = "序号($paddedSeq)_${StudentId}_${Name}_${ProjectName}"
$zipPath = Join-Path $OutDir "$archiveBase.zip"
if (Test-Path -LiteralPath $zipPath) {
    Remove-Item -LiteralPath $zipPath -Force
}

# 严格排除目录与禁止提交的敏感/依赖文件
$excludedDirs = @(
    '.git', 'node_modules', '.venv', 'venv', '__pycache__',
    'dist', 'logs', 'backups', '.pytest_cache', '.vscode', '.idea'
)
$excludedFilePatterns = @(
    '^\.env$',
    '^\.env\.local$',
    '^\.env\..+\.local$',
    '\.db$',
    '\.db-(journal|wal|shm)$',
    '\.sqlite3?$',
    '\.pyc$',
    '\.log$',
    '^Thumbs\.db$',
    '^\.DS_Store$'
)

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$allFiles = Get-ChildItem -LiteralPath $repoRoot -Recurse -File -Force
$selected = New-Object System.Collections.Generic.List[System.IO.FileInfo]

foreach ($file in $allFiles) {
    $rel = [System.IO.Path]::GetRelativePath($repoRoot, $file.FullName)
    $parts = $rel -split '[\\/]'

    $skip = $false
    if ($parts.Length -gt 1) {
        foreach ($seg in $parts[0..($parts.Length - 2)]) {
            if ($excludedDirs -contains $seg) {
                $skip = $true
                break
            }
        }
    }
    if ($skip) { continue }

    $leaf = $parts[-1]
    foreach ($pat in $excludedFilePatterns) {
        if ($leaf -match $pat) {
            $skip = $true
            break
        }
    }
    if ($skip) { continue }

    $selected.Add($file)
}

$zip = [System.IO.Compression.ZipFile]::Open($zipPath, [System.IO.Compression.ZipArchiveMode]::Create)
try {
    foreach ($file in $selected) {
        $relUnix = ([System.IO.Path]::GetRelativePath($repoRoot, $file.FullName)) -replace '\\', '/'
        $entryName = "$archiveBase/$relUnix"
        [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
            $zip,
            $file.FullName,
            $entryName,
            [System.IO.Compression.CompressionLevel]::Optimal
        ) | Out-Null
    }
} finally {
    $zip.Dispose()
}

# 安全复核：确认压缩包内零敏感/大体积禁项
$verifyZip = [System.IO.Compression.ZipFile]::OpenRead($zipPath)
try {
    $badEntries = @()
    foreach ($entry in $verifyZip.Entries) {
        if ($entry.FullName -match '(^|/)(node_modules|\.venv|\.env|\.git|dist|logs)/|(^|/)\.env$|\.db$') {
            $badEntries += $entry.FullName
        }
    }
    $entryCount = $verifyZip.Entries.Count
} finally {
    $verifyZip.Dispose()
}

if ($badEntries.Count -gt 0) {
    Remove-Item -LiteralPath $zipPath -Force
    throw "安全审计失败，检测到禁止打包文件：$($badEntries -join ', ')"
}

$sizeKB = [Math]::Round((Get-Item -LiteralPath $zipPath).Length / 1KB, 1)
Write-Host "打包完成：$zipPath" -ForegroundColor Green
Write-Host "包含文件：$entryCount 个 | 压缩包大小：${sizeKB} KB | 安全审计：通过（不含 .env / node_modules / .venv / *.db / logs）"
