# Run with Windows PowerShell 5.1. Passwords are only passed on anonymous stdin pipes.
[CmdletBinding()]
param(
    [ValidateSet('Drill','Create','Verify','VerifySaved')][string]$Action='Drill',
    [string]$JavaHome='C:\Program Files\Microsoft\jdk-17.0.20.101-hotspot',
    [string]$RecoveryFolder='G:\DishNest-Recovery',
    [switch]$GeneratePassword,
    [switch]$Record
)
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$java=Join-Path $JavaHome 'bin\java.exe'
$helper=Join-Path $PSScriptRoot 'recovery\PublisherRecovery.java'
$expected='c2c7dcb307420a1605c48a06a50d0893af1f606c2db45a95669735f2834e1012'
$sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
function Assert-DishNestPrivate([string]$Path,[switch]$Folder) {
    $item=Get-Item -LiteralPath $Path -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {throw 'Refusing redirected files or directories.'}
    $acl=Get-Acl -LiteralPath $Path
    if ($Folder -and !$acl.AreAccessRulesProtected) {throw 'Expected a protected folder.'}
    $rules=$acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])
    if ($rules.Count -ne 2 -or @($rules | Where-Object { $_.IdentityReference.Value -notin @($sid,'S-1-5-18') }).Count) {
        throw 'Unexpected access to recovery material.'
    }
}
function New-DishNestPassword {
    $random=New-Object byte[] 36
    $generator=[Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $generator.GetBytes($random)
        return ConvertTo-SecureString ([Convert]::ToBase64String($random)) -AsPlainText -Force
    } finally { $generator.Dispose(); [Array]::Clear($random,0,$random.Length) }
}
function Test-DishNestWindowsImport([string]$Path,[Security.SecureString]$Password) {
    $cert=[Security.Cryptography.X509Certificates.X509Certificate2]::new(
        $Path,$Password,[Security.Cryptography.X509Certificates.X509KeyStorageFlags]::EphemeralKeySet)
    $hash=[Security.Cryptography.SHA256]::Create()
    $rng=[Security.Cryptography.RandomNumberGenerator]::Create()
    $signer=$null
    $verifier=$null
    try {
        $fingerprint=[BitConverter]::ToString($hash.ComputeHash($cert.RawData)).Replace('-','')
        if ($fingerprint -ne $expected) {throw 'Windows imported a different certificate.'}
        $signer=[Security.Cryptography.X509Certificates.RSACertificateExtensions]::GetRSAPrivateKey($cert)
        $verifier=[Security.Cryptography.X509Certificates.RSACertificateExtensions]::GetRSAPublicKey($cert)
        $challenge=New-Object byte[] 64
        $rng.GetBytes($challenge)
        $algorithm=[Security.Cryptography.HashAlgorithmName]::SHA256
        $padding=[Security.Cryptography.RSASignaturePadding]::Pkcs1
        $signature=$signer.SignData($challenge,$algorithm,$padding)
        if (!$verifier.VerifyData($challenge,$signature,$algorithm,$padding)) {throw 'Windows signing test failed.'}
    } finally {
        if ($signer) {$signer.Dispose()}
        if ($verifier) {$verifier.Dispose()}
        $cert.Dispose()
        $hash.Dispose()
        $rng.Dispose()
    }
}
function Invoke-DishNestKeyCheck([string]$Source,[Security.SecureString]$Password,[string]$Destination,[Security.SecureString]$NewPassword,[switch]$ExpectFailure) {
    $start=[Diagnostics.ProcessStartInfo]::new()
    $start.FileName=$java
    $start.Arguments='"'+$helper+'" '
    if ($Destination) { $start.Arguments+='export "'+$Source+'" "'+$Destination+'"' }
    else { $start.Arguments+='verify "'+$Source+'"' }
    $start.UseShellExecute=$false
    $start.CreateNoWindow=$true
    $start.RedirectStandardInput=$true
    $start.RedirectStandardOutput=$true
    $start.RedirectStandardError=$true
    foreach ($key in @('JAVA_TOOL_OPTIONS','_JAVA_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH')) { $start.EnvironmentVariables.Remove($key) }
    $proc=[Diagnostics.Process]::Start($start)
    try {
        foreach ($secret in @($Password,$NewPassword)) {
            if ($null -eq $secret) {continue}
            $ptr=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
            try {
                for ($i=0;$i -lt $secret.Length;$i++){
                    $code=[Runtime.InteropServices.Marshal]::ReadInt16($ptr,2*$i)
                    if ($code -lt 32 -or $code -gt 126) {throw 'Use printable ASCII for portable recovery.'}
                    $proc.StandardInput.Write([char]$code)
                }
                $proc.StandardInput.WriteLine()
            } finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
        }
        $proc.StandardInput.Close()
        if (!$proc.WaitForExit(90000)) {throw 'Timed out testing signing recovery.'}
        $output=$proc.StandardOutput.ReadToEnd().Trim()
        $errors=$proc.StandardError.ReadToEnd()
        if ($ExpectFailure) {
            if ($proc.ExitCode -ne 1 -or $errors -notmatch 'Recovery operation failed: IOException') {throw 'Wrong-password rejection not verified.'}
        } elseif ($proc.ExitCode -ne 0 -or $output -ne "VERIFIED $expected") {throw 'Signing identity or password could not be verified.'}
    } finally {
        if (!$proc.HasExited) {$proc.Kill()}
        $proc.Dispose()
    }
}
if ($GeneratePassword -and $Action -ne 'Create') {throw 'Password generation is only for new recovery copies.'}
if ($Record -and $Action -ne 'VerifySaved') {throw 'Record only a completed local recovery check.'}
if ($Action -ne 'Verify') {
    $private=Join-Path $env:LOCALAPPDATA 'DishNest\publisher-private\.local-signing'
    if (!(Test-Path -LiteralPath $private)) {
        $private=Join-Path $env:LOCALAPPDATA 'Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\DishNest\publisher-private\.local-signing'
    }
    Assert-DishNestPrivate $private -Folder
    $saved=Join-Path $private 'recovery-password.clixml'
}
if ($Action -eq 'Drill') {
    $file=Join-Path $private ('drill-'+[guid]::NewGuid().ToString('N')+'.p12')
} else {
    if ($RecoveryFolder -notmatch '^[a-zA-Z]:\\[a-zA-Z0-9_-]+$') {throw 'Use a dedicated top-level folder on a local drive.'}
    $drive=[IO.DriveInfo]::new($RecoveryFolder.Substring(0,1))
    if ($drive.DriveFormat -ne 'NTFS' -or $drive.DriveType -ne 'Fixed') {throw 'Local fixed NTFS storage required.'}
    if ($Action -eq 'Create' -and !(Test-Path -LiteralPath $RecoveryFolder)) {
        $security=[Security.AccessControl.DirectorySecurity]::new()
        $security.SetAccessRuleProtection($true,$false)
        foreach ($who in @($sid,'S-1-5-18')) {
            $identity=[Security.Principal.SecurityIdentifier]::new($who)
            $security.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new($identity,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
        }
        [void][IO.Directory]::CreateDirectory($RecoveryFolder,$security)
    }
    Assert-DishNestPrivate $RecoveryFolder -Folder
    $file=Join-Path $RecoveryFolder 'DishNest-release.p12'
}
$pass=$null
$wrong=$null
$sourceCredential=$null
$created=$false
try {
    if ($Action -in @('Create','Drill')) {
        if (Test-Path -LiteralPath $file) {throw 'Refusing to overwrite a recovery copy.'}
        $original=Join-Path $private 'dishnest-release.jks'
        $credential=Join-Path $private 'credentials.clixml'
        Assert-DishNestPrivate $original
        Assert-DishNestPrivate $credential
        $before=(Get-FileHash -LiteralPath $original).Hash
        $sourceCredential=Import-Clixml -LiteralPath $credential
        if ($sourceCredential.UserName -ne 'dishnest-release') {throw 'Alias mismatch.'}
        if ($Action -eq 'Drill' -or $GeneratePassword) {
            $pass=New-DishNestPassword
            if ($GeneratePassword) {
                $pass | Export-Clixml -LiteralPath $saved -NoClobber
                Assert-DishNestPrivate $saved
            }
        } else {
            $pass=Read-Host 'New backup password (20+ printable ASCII characters, save privately)' -AsSecureString
            $confirm=Read-Host 'Confirm backup password' -AsSecureString
            try {
                if ($pass.Length -lt 20 -or [Net.NetworkCredential]::new('',$pass).Password -cne [Net.NetworkCredential]::new('',$confirm).Password) {throw 'Password too short or mismatched.'}
            } finally {$confirm.Dispose()}
        }
        Invoke-DishNestKeyCheck $original $sourceCredential.Password $file $pass
        $created=$true
        if ((Get-FileHash -LiteralPath $original).Hash -ne $before) {throw 'Source changed during verification.'}
    } elseif ($Action -eq 'VerifySaved') {
        Assert-DishNestPrivate $saved
        $pass=Import-Clixml -LiteralPath $saved
    } else {
        $pass=Read-Host 'Recovery password' -AsSecureString
    }
    Assert-DishNestPrivate $file
    Invoke-DishNestKeyCheck $file $pass
    $wrong=New-DishNestPassword
    Invoke-DishNestKeyCheck $file $wrong -ExpectFailure
    Test-DishNestWindowsImport $file $pass
    if ($Record) {
        $production=Get-Content -Raw -LiteralPath (Join-Path $root 'artifacts/production-candidate.json') | ConvertFrom-Json
        if (!$production.signed -or $production.certificateSha256 -ne $expected) {throw 'Unexpected candidate certificate.'}
        $sourceDisk=Get-Partition -DriveLetter $private.Substring(0,1)
        $backupDisk=Get-Partition -DriveLetter $file.Substring(0,1)
        if ($null -eq $sourceDisk.DiskNumber -or $null -eq $backupDisk.DiskNumber -or
            $sourceDisk.DiskNumber -eq $backupDisk.DiskNumber) {throw 'Separate recovery disk required.'}
        [ordered]@{
            checkedAt=[DateTime]::UtcNow.ToString('o')
            certificateSha256=$expected
            controllerSha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()
            helperSha256=(Get-FileHash -LiteralPath $helper).Hash.ToLowerInvariant()
            format='PKCS12'
            separateLocalDisk=$true
            protectedAccess=$true
            javaPrivateKeyChallenge=$true
            windowsEphemeralPrivateKeyChallenge=$true
            rejectedIncorrectPassword=$true
            passwordSource='Windows DPAPI on original computer'
            independentPasswordConfirmed=$false
            otherMachineRecoveryVerified=$false
            releaseApproval=$false
        } | ConvertTo-Json | Set-Content -Encoding ascii (Join-Path $root 'artifacts/publisher-recovery.json')
    }
    Write-Output "Verified production certificate, private-key challenge and wrong-password rejection ($Action)."
} finally {
    if ($pass) {$pass.Dispose()}
    if ($wrong) {$wrong.Dispose()}
    if ($sourceCredential) {$sourceCredential.Password.Dispose()}
    if ($created -and $Action -eq 'Drill') {Remove-Item -LiteralPath $file}
}
