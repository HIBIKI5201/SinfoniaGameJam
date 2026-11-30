<#
.SYNOPSIS
    運営リポジトリのセットアップ。サブモジュールを取得し、Git を設定してから、
    Unity プロジェクト側のセットアップ（SinfoniaGameJam_Unity/Tools/Setup-Project.ps1）を実行する。
.PARAMETER Check
    何も変更せず、確認だけを行う。
#>
param(
    [switch]$Check
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$root = Split-Path -Parent $PSScriptRoot
$unityProject = Join-Path $root 'SinfoniaGameJam_Unity'
$problems = 0

function Write-Ok($message) { Write-Host "[OK]   $message" -ForegroundColor Green }
function Write-Fix($message) { Write-Host "[FIX]  $message" -ForegroundColor Cyan }
function Write-Ng($message) { Write-Host "[NG]   $message" -ForegroundColor Red; $script:problems++ }
function Write-Hint($message) { Write-Host "       $message" -ForegroundColor Yellow }

Write-Host "=== Sinfonia GameJam 運営リポジトリのセットアップ ===" -ForegroundColor White
Write-Host "リポジトリ: $root"
if ($Check) { Write-Host "(確認のみ: 何も変更しません)" }
Write-Host ""

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Ng "git が見つかりません。"
    Write-Hint "https://git-scm.com/ から Git for Windows を入れてください。"
    exit 1
}

# --- Git の設定 -------------------------------------------------------------
$settings = [ordered]@{
    'submodule.recurse' = 'true'   # pull / checkout でサブモジュールも追従させる
    'core.longpaths'    = 'true'
}
foreach ($key in $settings.Keys) {
    $want = $settings[$key]
    $have = git -C $root config --local --get $key 2>$null
    if ($have -eq $want) {
        Write-Ok "git config $key = $want"
    }
    elseif ($Check) {
        Write-Ng "git config $key が $want ではありません（現在: '$have'）。"
    }
    else {
        git -C $root config --local $key $want
        Write-Fix "git config $key = $want を設定しました"
    }
}

# --- サブモジュール ---------------------------------------------------------
$projectVersion = Join-Path $unityProject 'ProjectSettings\ProjectVersion.txt'
if (Test-Path $projectVersion) {
    Write-Ok "サブモジュール SinfoniaGameJam_Unity"
}
elseif ($Check) {
    Write-Ng "サブモジュール SinfoniaGameJam_Unity が取得されていません。"
}
else {
    git -C $root submodule update --init --recursive
    if ($LASTEXITCODE -eq 0 -and (Test-Path $projectVersion)) {
        Write-Fix "サブモジュール SinfoniaGameJam_Unity を取得しました"
    }
    else {
        Write-Ng "サブモジュール SinfoniaGameJam_Unity を取得できませんでした。"
        Write-Hint "ネットワークと GitHub の権限を確かめて、git submodule update --init を実行してください。"
    }
}

# --- Unity プロジェクト側 ---------------------------------------------------
$projectSetup = Join-Path $unityProject 'Tools\Setup-Project.ps1'
if (Test-Path $projectSetup) {
    Write-Host ""
    $arguments = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $projectSetup)
    if ($Check) { $arguments += '-Check' }
    & powershell @arguments
    if ($LASTEXITCODE -ne 0) { $problems++ }
}

Write-Host ""
if ($problems -eq 0) {
    Write-Host "運営リポジトリのセットアップは完了しています。" -ForegroundColor Green
    exit 0
}
else {
    Write-Host "問題があります。上の [NG] を確認してください。" -ForegroundColor Red
    exit 1
}
