$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
foreach ($name in @('Start-UniversalMail.ps1', 'Stop-UniversalMail.ps1', 'Set-UniversalMailSender.ps1')) {
    $tokens = $null; $errors = $null
    [System.Management.Automation.Language.Parser]::ParseFile((Join-Path $root $name), [ref]$tokens, [ref]$errors) | Out-Null
    if ($errors.Count) { throw ($errors | Out-String) }
}
$global:UniversalMailSmokeCalls = @()
function global:docker {
    $global:UniversalMailSmokeCalls += ,@($args)
    $global:LASTEXITCODE = 0
    if ($args[0] -eq 'context') { 'npipe:////./pipe/dockerDesktopLinuxEngine'; return }
    if ($args[0] -eq 'info') { 'linux'; return }
    if ($args[0] -eq 'compose' -and $args[1] -eq 'version') { '2.30.0'; return }
    throw 'Read-only preflight unexpectedly tried to modify Docker.'
}
try {
    & (Join-Path $root 'Start-UniversalMail.ps1') -CheckOnly
    if ($global:UniversalMailSmokeCalls.Count -ne 3) { throw 'Preflight did not check context, engine and Compose exactly once.' }
    if (Test-Path (Join-Path $root '.env')) { throw 'CheckOnly created configuration.' }
    Write-Host 'PowerShell parsing and read-only preflight passed.'
} finally {
    Remove-Item Function:\docker
    Remove-Variable UniversalMailSmokeCalls -Scope Global -ErrorAction SilentlyContinue
}
$global:TestMailConfig = [pscustomobject]@{TrustedSendersAndDomains=@('keep@example.com');BlockedSendersAndDomains=@('blocked@example.com')}
function global:Get-MailboxJunkEmailConfiguration {
    param($Identity, $ErrorAction)
    $global:TestMailConfig
}
function global:Set-MailboxJunkEmailConfiguration {
    param($Identity, $ErrorAction, $TrustedSendersAndDomains, $BlockedSendersAndDomains)
    if ($TrustedSendersAndDomains.ContainsKey('Add')) {
        $global:TestMailConfig.TrustedSendersAndDomains += $TrustedSendersAndDomains.Add
    } else { throw 'Unexpected modification' }
}
try {
    $scriptPath = Join-Path $root 'Set-UniversalMailSender.ps1'
    $grant = & $scriptPath -Mailbox 'owner@example.com' -Action Trust -Sender 'test@example.com' -Confirm:$false
    if (-not $grant.Verified -or -not $grant.Changed -or $global:TestMailConfig.TrustedSendersAndDomains.Count -ne 2) { throw 'Sender test failed' }
    $again = & $scriptPath -Mailbox 'owner@example.com' -Action Trust -Sender 'test@example.com' -Confirm:$false
    if ($again.Changed) { throw 'Repeated change' }
    try {
        & $scriptPath -Mailbox 'owner@example.com' -Action Trust -Sender 'blocked@example.com' -Confirm:$false
        throw 'Conflict missed'
    } catch { if ($_.Exception.Message -notmatch '^Conflicting sender') { throw } }
} finally {
    Remove-Item Function:\Get-MailboxJunkEmailConfiguration
    Remove-Item Function:\Set-MailboxJunkEmailConfiguration
    Remove-Variable TestMailConfig -Scope Global
}
