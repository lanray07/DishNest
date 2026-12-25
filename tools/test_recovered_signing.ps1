# Local Windows recovery drill only. Never upload or replace the production binary.
param([string]$JavaHome='C:\Program Files\Microsoft\jdk-17.0.20.101-hotspot')
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$backup='G:\DishNest-Recovery\DishNest-release.p12'
$credential=Join-Path $env:LOCALAPPDATA 'DishNest\publisher-private\.local-signing\recovery-password.clixml'
if (!(Test-Path -LiteralPath $credential)) {
    $credential=Join-Path $env:LOCALAPPDATA 'Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\DishNest\publisher-private\.local-signing\recovery-password.clixml'
}
$unsigned='build/production-candidate/app/outputs/apk/release/app-release-unsigned.apk'
$inputFile=Join-Path $root $unsigned
$signer=Join-Path $env:LOCALAPPDATA 'Android/Sdk/build-tools/35.0.0/lib/apksigner.jar'
$dir=Join-Path $root ('build/recovery-sign-'+[guid]::NewGuid().ToString('N'))
$trial=Join-Path $dir 'trial.apk'
& (Join-Path $PSScriptRoot 'recover_publisher.ps1') -Action VerifySaved -JavaHome $JavaHome
& python (Join-Path $PSScriptRoot 'production_candidate_evidence.py')
if ($LASTEXITCODE) {throw 'Current production evidence required.'}
$candidate=Get-Content -LiteralPath (Join-Path $root 'artifacts/production-candidate.json') -Raw | ConvertFrom-Json
$original=Join-Path $root $candidate.apk
if ((Get-FileHash -LiteralPath $inputFile).Hash -ne $candidate.evidenceSha256.$unsigned) {throw 'Unexpected unsigned APK.'}
$info=[Diagnostics.ProcessStartInfo]::new()
$info.FileName=Join-Path $JavaHome 'bin/java.exe'
$info.Arguments='-jar "'+$signer+'" sign --ks "'+$backup+'" --ks-type PKCS12 --ks-key-alias dishnest-release --ks-pass stdin --out "'+$trial+'" "'+$inputFile+'"'
$info.UseShellExecute=$false
$info.CreateNoWindow=$true
$info.RedirectStandardInput=$true
$info.RedirectStandardOutput=$true
$info.RedirectStandardError=$true
foreach ($key in @('JAVA_TOOL_OPTIONS','_JAVA_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH')) { $info.EnvironmentVariables.Remove($key) }
$secret=Import-Clixml -LiteralPath $credential
$proc=$null
New-Item -ItemType Directory -Path $dir | Out-Null
try {
    $proc=[Diagnostics.Process]::Start($info)
    $ptr=[Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
    try {
        for ($i=0;$i -lt $secret.Length;$i++) {
            $proc.StandardInput.Write([char][Runtime.InteropServices.Marshal]::ReadInt16($ptr,2*$i))
        }
        $proc.StandardInput.WriteLine()
    } finally {[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)}
    $proc.StandardInput.Close()
    if (!$proc.WaitForExit(90000) -or $proc.ExitCode -ne 0) {throw 'Recovery APK signing failed.'}
    $verification=& $info.FileName -jar $signer verify --print-certs $trial
    if ($LASTEXITCODE -or ($verification -join ' ') -notmatch ('certificate SHA-256 digest: '+$candidate.certificateSha256)) {
        throw 'Recovered APK signer does not match.'
    }
    $hash=(Get-FileHash -LiteralPath $trial).Hash.ToLowerInvariant()
    if ($hash -ne $candidate.apkSha256 -or $hash -ne (Get-FileHash -LiteralPath $original).Hash) {
        throw 'Recovered APK differs from the original production file.'
    }
} finally {
    $secret.Dispose()
    if ($proc) {
        if (!$proc.HasExited) {$proc.Kill()}
        $proc.Dispose()
    }
    foreach ($item in @($trial,($trial+'.idsig'))) {
        if (Test-Path -LiteralPath $item) {Remove-Item -LiteralPath $item}
    }
    [IO.Directory]::Delete($dir)
}
[ordered]@{
    checkedAt=[DateTime]::UtcNow.ToString('o')
    controllerSha256=(Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLowerInvariant()
    unsignedApkSha256=$candidate.evidenceSha256.$unsigned
    versionCode=$candidate.versionCode
    certificateSha256=$candidate.certificateSha256
    recoveredApkSha256=$hash
    byteIdenticalToProduction=$true
    recoveredSignerVerified=$true
    temporaryCopyRemoved=!(Test-Path -LiteralPath $dir)
    independentMachine=$false
    uploaded=$false
} | ConvertTo-Json | Set-Content -Encoding ascii (Join-Path $root 'artifacts/recovered-signing-test.json')
Write-Output 'Recovered signing key produced a byte-identical production APK.'
