param([Parameter(Mandatory)][string]$Source, [Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference = 'Stop'
if ($env:EXPECTED -notmatch '^[0-9a-fA-F]{64}$') { throw 'Missing SHA-256 certificate pin' }
$sig = Get-AuthenticodeSignature -LiteralPath $Source
if ($sig.Status -ne 'Valid' -or $sig.SignatureType -ne 'Authenticode' -or !$sig.TimeStamperCertificate) {
    throw 'Expected valid timestamped Authenticode signature'
}
if ($sig.SignerCertificate.GetCertHashString([System.Security.Cryptography.HashAlgorithmName]::SHA256) -ne $env:EXPECTED) {
    throw 'Unexpected signing certificate'
}
$before = (Get-Item -LiteralPath $Destination).VersionInfo
$after = (Get-Item -LiteralPath $Source).VersionInfo
if ($after.ProductName -ne 'VAPTForge' -or !$after.ProductVersion -or $after.ProductVersion -ne $before.ProductVersion -or $after.FileDescription -ne $before.FileDescription) {
    throw 'Unexpected product, version or executable'
}
Copy-Item -LiteralPath $Source -Destination $Destination -Force
