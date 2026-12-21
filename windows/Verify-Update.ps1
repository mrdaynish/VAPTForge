# Verification only. Obtain both expected values from an independent trusted channel.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string] $Installer,
    [Parameter(Mandatory)][ValidatePattern('^[a-fA-F0-9]{64}$')][string] $ExpectedSha256,
    [Parameter(Mandatory)][ValidatePattern('^[a-fA-F0-9]{64}$')][string] $SignerCertificateSha256,
    [version] $InstalledVersion = '5.0.0.0'
)
$ErrorActionPreference = 'Stop'
$file = Get-Item -LiteralPath $Installer
if ($file.Extension -ne '.exe') { throw 'Choose the Windows installer.' }
if ((Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash -ne $ExpectedSha256) { throw 'Unexpected file hash.' }
$auth = Get-AuthenticodeSignature -LiteralPath $file.FullName
if ($auth.Status -ne 'Valid' -or !$auth.SignerCertificate) { throw 'Publisher could not be verified.' }
$sha = [Security.Cryptography.SHA256]::Create()
try {
    $pin = [BitConverter]::ToString($sha.ComputeHash($auth.SignerCertificate.RawData)).Replace('-', '')
} finally { $sha.Dispose() }
if ($pin -ne $SignerCertificateSha256) { throw 'Unexpected signing certificate.' }
if ($file.VersionInfo.ProductName -ne 'VAPTForge' -or [version]$file.VersionInfo.FileVersion -le $InstalledVersion) { throw 'Wrong product or version.' }
Write-Output 'Signature, publisher fingerprint, file hash and version verified. No software has been installed.'
