#Requires -Version 5.1
<#
.SYNOPSIS
Change one sender in a mailbox using an existing authorized Exchange PowerShell session.
.DESCRIPTION
Requires Get-MailboxJunkEmailConfiguration and Set-MailboxJunkEmailConfiguration.
Uses incremental updates only. A listing conflict needs separate review.
#>
[CmdletBinding(SupportsShouldProcess = $true, ConfirmImpact = 'High')]
param(
    [Parameter(Mandatory = $true)][string]$Mailbox,
    [Parameter(Mandatory = $true)][string]$Sender,
    [Parameter(Mandatory = $true)][ValidateSet('Trust','Untrust','Block','Unblock')][string]$Action
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
foreach ($address in @($Mailbox, $Sender)) {
    $parsed = [System.Net.Mail.MailAddress]::new($address)
    if ($parsed.Address -cne $address -or $address -match '[\s*?\[\]]') {
        throw 'Supply a single exact SMTP address for each parameter.'
    }
}
$trust = $Action -in @('Trust','Untrust')
$add = $Action -in @('Trust','Block')
$field = if ($trust) { 'TrustedSendersAndDomains' } else { 'BlockedSendersAndDomains' }
$opposite = if ($trust) { 'BlockedSendersAndDomains' } else { 'TrustedSendersAndDomains' }
$before = Get-MailboxJunkEmailConfiguration -Identity $Mailbox -ErrorAction Stop
$domain = $Sender.Split('@')[-1]
if ($add -and @($before.$opposite | Where-Object { $_ -in @($Sender, $domain, "@$domain") }).Count -gt 0) {
    throw 'Conflicting sender or domain entry. Review both lists first.'
}
$changed = $false
if (($before.$field -contains $Sender) -ne $add) {
    if (-not $PSCmdlet.ShouldProcess($Mailbox, "$Action $Sender")) { return }
    $change = if ($add) { @{Add=$Sender} } else { @{Remove=$Sender} }
    $params = @{Identity=$Mailbox; ErrorAction='Stop'}
    $params[$field] = $change
    Set-MailboxJunkEmailConfiguration @params
    $changed = $true
}
$after = Get-MailboxJunkEmailConfiguration -Identity $Mailbox -ErrorAction Stop
if (($after.$field -contains $Sender) -ne $add) { throw 'List read-back failed. Inspect the mailbox before retrying.' }
[pscustomobject]@{List=$field; EntryPresent=$add; Changed=$changed; Verified=$true; FutureDeliveryVerified=$false}
