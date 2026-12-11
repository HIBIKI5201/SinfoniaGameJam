<#
.SYNOPSIS
    指定したチームの GitHub リポジトリ（本体 Public ＋ AssetStoreTools サブモジュール Private）へ
    メンバーを Collaborator として招待する CLI ツール。
.PARAMETER Team
    対象チーム（A〜F。TeamA や チームA の表記にも対応）。
.PARAMETER Username
    招待する GitHub ユーザー名（複数指定可。@user や GitHub URL からも自動抽出する）。
.PARAMETER Permission
    付与する権限（pull / triage / push / maintain / admin。既定は push）。
.PARAMETER DryRun
    実際の招待を送信せず、ユーザー存在確認と対象リポジトリの確認のみを行う。
.PARAMETER Status
    現在の Collaborator および保留中の招待一覧を表示する（Team 省略時は A〜F 全チーム）。
.PARAMETER Owner
    リポジトリのオーナー名（既定は HIBIKI5201）。
#>
param(
    [Parameter(Position = 0)]
    [string]$Team,

    [Parameter(Position = 1)]
    [string[]]$Username,

    [ValidateSet('pull', 'triage', 'push', 'maintain', 'admin')]
    [string]$Permission = 'push',

    [switch]$DryRun,

    [switch]$Status,

    [string]$Owner = 'HIBIKI5201'
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$script:AllTeams = @('A', 'B', 'C', 'D', 'E', 'F')
$script:Problems = 0

function Write-Ok($message) { Write-Host "[OK]      $message" -ForegroundColor Green }
function Write-Fix($message) { Write-Host "[INVITED] $message" -ForegroundColor Cyan }
function Write-Dry($message) { Write-Host "[DRYRUN]  $message" -ForegroundColor Yellow }
function Write-Ng($message) { Write-Host "[NG]      $message" -ForegroundColor Red; $script:Problems++ }
function Write-Hint($message) { Write-Host "          $message" -ForegroundColor Yellow }

function Invoke-Gh {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$Arguments
    )

    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $raw = & gh @Arguments 2>&1
        $code = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $prevPref
    }

    $lines = @()
    if ($null -ne $raw) {
        $lines = @($raw | ForEach-Object { $_.ToString() })
    }

    return [pscustomobject]@{
        ExitCode = $code
        Output   = ($lines -join "`n").Trim()
        Lines    = $lines
    }
}

function Test-Prerequisites {
    if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
        Write-Ng "gh (GitHub CLI) が見つかりません。"
        Write-Hint "https://cli.github.com/ から GitHub CLI をインストールしてください。"
        return $false
    }

    $auth = Invoke-Gh -Arguments @('auth', 'status')
    if ($auth.ExitCode -ne 0) {
        Write-Ng "GitHub CLI (gh) にログインしていません。"
        Write-Hint "gh auth login を実行してから再度お試しください。"
        return $false
    }

    return $true
}

function Normalize-Team {
    param([string]$Raw)

    if ([string]::IsNullOrWhiteSpace($Raw)) {
        return $null
    }

    $trimmed = $Raw.Trim()
    if ($trimmed -match '^(?:チーム|team)?\s*([A-Fa-f])$') {
        return $Matches[1].ToUpperInvariant()
    }

    return $null
}

function Normalize-Username {
    param([string]$Raw)

    if ([string]::IsNullOrWhiteSpace($Raw)) {
        return $null
    }

    $candidate = $Raw.Trim()
    if ($candidate -match 'https?://github\.com/([^/\s?#]+)') {
        $candidate = $Matches[1]
    }
    $candidate = $candidate.TrimStart('@').Trim()

    if ($candidate -match '^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$') {
        return $candidate
    }

    return $null
}

function Split-UserInputs {
    param([string[]]$RawInputs)

    $items = @()
    foreach ($entry in $RawInputs) {
        if ([string]::IsNullOrWhiteSpace($entry)) { continue }
        foreach ($part in ($entry -split '[\s,、]+')) {
            if (-not [string]::IsNullOrWhiteSpace($part)) {
                $items += $part.Trim()
            }
        }
    }
    return $items
}

function Get-TeamRepos {
    param([string]$TeamCode)

    return @(
        "$Owner/SinfoniaGameJam2026_Team$TeamCode",
        "$Owner/SinfoniaGameJam2026_Team${TeamCode}_AssetStoreTools"
    )
}

function Show-TeamStatus {
    param([string[]]$TargetTeams)

    foreach ($t in $TargetTeams) {
        Write-Host ""
        Write-Host "=== チーム$t ===" -ForegroundColor White
        foreach ($repo in (Get-TeamRepos -TeamCode $t)) {
            Write-Host "  [$repo]" -ForegroundColor Cyan

            $collabRes = Invoke-Gh -Arguments @('api', "repos/$repo/collaborators?per_page=100")
            if ($collabRes.ExitCode -ne 0) {
                Write-Ng "Collaborator 一覧の取得に失敗しました ($repo): $($collabRes.Output)"
            }
            else {
                $collabObjs = if ([string]::IsNullOrWhiteSpace($collabRes.Output)) { @() } else { @($collabRes.Output | ConvertFrom-Json) }
                $collabs = @($collabObjs | ForEach-Object { "$($_.login) ($($_.role_name))" })
                $collabText = if ($collabs.Count -gt 0) { $collabs -join ', ' } else { 'なし' }
                Write-Host "    Collaborators : $collabText"
            }

            $invRes = Invoke-Gh -Arguments @('api', "repos/$repo/invitations?per_page=100")
            if ($invRes.ExitCode -ne 0) {
                Write-Ng "保留中の招待一覧の取得に失敗しました ($repo): $($invRes.Output)"
            }
            else {
                $invObjs = if ([string]::IsNullOrWhiteSpace($invRes.Output)) { @() } else { @($invRes.Output | ConvertFrom-Json) }
                $invs = @($invObjs | ForEach-Object { "$($_.invitee.login) (pending)" })
                $invText = if ($invs.Count -gt 0) { $invs -join ', ' } else { 'なし' }
                Write-Host "    承認待ち招待  : $invText"
            }
        }
    }
}

function Invoke-TeamInvite {
    param(
        [string]$TeamCode,
        [string]$RawUser
    )

    $normalized = Normalize-Username -Raw $RawUser
    if (-not $normalized) {
        Write-Ng "GitHub ユーザー名の形式が不正です: '$RawUser'"
        return $false
    }

    $userRes = Invoke-Gh -Arguments @('api', "users/$normalized", '--jq', '.login')
    if ($userRes.ExitCode -ne 0 -or [string]::IsNullOrWhiteSpace($userRes.Output)) {
        Write-Ng "GitHub ユーザー '$normalized' が見つかりません。"
        return $false
    }

    $login = $userRes.Output.Trim()
    $allOk = $true

    foreach ($repo in (Get-TeamRepos -TeamCode $TeamCode)) {
        $checkCollab = Invoke-Gh -Arguments @('api', "repos/$repo/collaborators/$login")
        if ($checkCollab.ExitCode -eq 0) {
            Write-Ok "すでに Collaborator です ($repo : $login)"
            continue
        }

        $checkInv = Invoke-Gh -Arguments @('api', "repos/$repo/invitations?per_page=100")
        if ($checkInv.ExitCode -eq 0 -and -not [string]::IsNullOrWhiteSpace($checkInv.Output)) {
            $invObjs = @($checkInv.Output | ConvertFrom-Json)
            $pending = @($invObjs | Where-Object { $_.invitee.login -and $_.invitee.login.Equals($login, [System.StringComparison]::OrdinalIgnoreCase) })
            if ($pending.Count -gt 0) {
                Write-Ok "招待送信済み（承認待ち） ($repo : $login)"
                continue
            }
        }

        if ($DryRun) {
            Write-Dry "$repo へ $login ($Permission) を招待予定"
            continue
        }

        $inviteRes = Invoke-Gh -Arguments @('api', '-X', 'PUT', "repos/$repo/collaborators/$login", '-f', "permission=$Permission")
        if ($inviteRes.ExitCode -eq 0) {
            Write-Fix "$repo へ $login ($Permission) の招待を送信しました"
        }
        else {
            Write-Ng "$repo への招待送信に失敗しました ($login): $($inviteRes.Output)"
            $allOk = $false
        }
    }

    return $allOk
}

# --- メイン処理 -------------------------------------------------------------
if (-not (Test-Prerequisites)) {
    exit 1
}

if ($Status) {
    $targetTeams = $script:AllTeams
    if (-not [string]::IsNullOrWhiteSpace($Team)) {
        $normTeam = Normalize-Team -Raw $Team
        if (-not $normTeam) {
            Write-Ng "チーム指定が不正です: '$Team'（A〜F を指定してください）"
            exit 1
        }
        $targetTeams = @($normTeam)
    }

    Show-TeamStatus -TargetTeams $targetTeams
    if ($script:Problems -gt 0) { exit 1 }
    exit 0
}

$hasTeamArg = -not [string]::IsNullOrWhiteSpace($Team)
$userList = Split-UserInputs -RawInputs $Username
$hasUserArg = $userList.Count -gt 0

if ($hasTeamArg -or $hasUserArg) {
    $teamInput = $Team
    if (-not $hasTeamArg) {
        $teamInput = Read-Host 'チーム (A-F)'
    }

    $teamCode = Normalize-Team -Raw $teamInput
    if (-not $teamCode) {
        Write-Ng "チーム指定が不正です: '$teamInput'（A〜F を指定してください）"
        exit 1
    }

    if (-not $hasUserArg) {
        $rawUsers = Read-Host 'GitHub ユーザー名 (URL可・カンマ/空白区切りで複数可)'
        $userList = Split-UserInputs -RawInputs @($rawUsers)
    }

    if ($userList.Count -eq 0) {
        Write-Ng "GitHub ユーザー名が指定されていません。"
        exit 1
    }

    $modeLabel = if ($DryRun) { ' [DRYRUN]' } else { '' }
    Write-Host "=== チーム$teamCode への招待$modeLabel ===" -ForegroundColor White
    foreach ($u in $userList) {
        [void](Invoke-TeamInvite -TeamCode $teamCode -RawUser $u)
    }

    if ($script:Problems -gt 0) { exit 1 }
    exit 0
}

# --- 対話モード -------------------------------------------------------------
Write-Host "=== Sinfonia GameJam GitHub チーム招待ツール ===" -ForegroundColor White
if ($DryRun) {
    Write-Host "(DryRun モード: 実際の招待は送信しません)" -ForegroundColor Yellow
}
Write-Host "チームの本体リポジトリと _AssetStoreTools サブモジュールの両方へ招待を送ります。"
Write-Host "終了するにはチーム入力で Enter または q を入力してください。"

while ($true) {
    Write-Host ""
    $teamRaw = Read-Host 'チーム (A-F / q で終了)'
    if ([string]::IsNullOrWhiteSpace($teamRaw) -or $teamRaw.Trim() -match '^(q|quit|exit)$') {
        break
    }

    $teamCode = Normalize-Team -Raw $teamRaw
    if (-not $teamCode) {
        Write-Ng "チームは A〜F で指定してください（入力: '$teamRaw'）。"
        continue
    }

    $usersRaw = Read-Host 'GitHub ユーザー名 (URL可・カンマ/空白区切りで複数可)'
    $targets = Split-UserInputs -RawInputs @($usersRaw)
    if ($targets.Count -eq 0) {
        Write-Hint "ユーザー名が空のためスキップしました。"
        continue
    }

    foreach ($u in $targets) {
        [void](Invoke-TeamInvite -TeamCode $teamCode -RawUser $u)
    }
}

Write-Host "終了しました。" -ForegroundColor Gray
exit 0
