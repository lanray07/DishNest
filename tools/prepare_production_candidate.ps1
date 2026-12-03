param(
    [string]$JavaHome = 'C:\Program Files\Microsoft\jdk-17.0.20.101-hotspot',
    [string]$PublisherPrivatePath = (Join-Path $env:LOCALAPPDATA 'DishNest/publisher-private'),
    [switch]$UnsignedOnly,
    [switch]$Offline
)
$ErrorActionPreference = 'Stop'
$rootTask = Split-Path -Parent $PSScriptRoot
$privateTask = $PublisherPrivatePath
if (-not $PSBoundParameters.ContainsKey('PublisherPrivatePath') -and -not (Test-Path -LiteralPath $privateTask)) {
    # Desktop app filesystem redirection can retain the original protected folder here.
    $redirectedTask = Join-Path $env:LOCALAPPDATA 'Packages/OpenAI.Codex_2p2nqsd0c76g0/LocalCache/Local/DishNest/publisher-private'
    if (Test-Path -LiteralPath $redirectedTask) { $privateTask = $redirectedTask }
}
$signingTask = Join-Path $privateTask '.local-signing'
$sdkTask = Join-Path $env:LOCALAPPDATA 'Android/Sdk/build-tools/35.0.0'
$outputTask = Join-Path $rootTask 'build/production-candidate'
$sidTask = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
if (-not $UnsignedOnly) {
    if (-not (Get-Acl -LiteralPath $privateTask).AreAccessRulesProtected) { throw 'Protected NTFS publisher storage required' }
    $rulesTask = (Get-Acl -LiteralPath $signingTask).GetAccessRules($true,$true,[System.Security.Principal.SecurityIdentifier])
    if (@($rulesTask | Where-Object { $_.IdentityReference.Value -notin @($sidTask,'S-1-5-18') }).Count) { throw 'Unexpected signing-key access' }
    foreach ($requiredTask in @('dishnest-release.jks','credentials.clixml')) {
        if (-not (Test-Path -LiteralPath (Join-Path $signingTask $requiredTask))) { throw 'Existing publisher signing identity required; never generate a replacement' }
    }
}
$previousJavaTask = $env:JAVA_HOME
$previousStoreTask = $env:DISHNEST_STORE_PASSWORD
$previousKeyTask = $env:DISHNEST_KEY_PASSWORD
$previousKeystoreTask = $env:DISHNEST_KEYSTORE
$previousAliasTask = $env:DISHNEST_KEY_ALIAS
Push-Location $rootTask
try {
    $env:JAVA_HOME = $JavaHome
    # Always build unsigned, then sign explicitly with DishNest's verified identity.
    $env:DISHNEST_KEYSTORE = $null
    $env:DISHNEST_KEY_ALIAS = $null
    $env:DISHNEST_STORE_PASSWORD = $null
    $env:DISHNEST_KEY_PASSWORD = $null
    # All configuration here is public. Private billing keys remain server-side.
    & python tools/production_candidate_evidence.py --check-inputs
    if ($LASTEXITCODE -ne 0) { throw 'Production inputs failed validation' }
    $deploymentTask = Get-Content artifacts/billing-deployment.json -Raw | ConvertFrom-Json
    $profileTask = @($deploymentTask.checks | Where-Object { $_.profile -eq 'production' })
    if ($profileTask.Count -ne 1) { throw 'One production profile required' }
    New-Item -ItemType Directory -Path $outputTask -Force | Out-Null
    $initTask = Join-Path $outputTask 'isolated.gradle'
    @'
allprojects {
    layout.buildDirectory.set(new File(rootProject.projectDir, "build/production-candidate/" + (project.path == ':' ? 'root' : project.path.substring(1).replace(':','/'))))
}
'@ | Set-Content -LiteralPath $initTask -Encoding ascii
    # Python combines native streams without PowerShell 5 treating stderr warnings as exceptions.
    @'
import json, subprocess, sys
from pathlib import Path
profile=next(p for p in json.loads(Path('artifacts/billing-deployment.json').read_text())['checks'] if p['profile']=='production')
args=['gradlew.bat','--no-daemon','--max-workers=2','--console=plain','-I','build/production-candidate/isolated.gradle',':app:assembleRelease',':app:lintRelease','-Pdishnest.billing.enabled=true','-Pdishnest.billing.environment=production','-Pdishnest.billing.url='+profile['endpoint'],'-Pdishnest.billing.publicKey='+profile['public_key']]
if sys.argv[1]=='True':args.insert(1,'--offline')
with Path('build/production-candidate/build.log').open('wb') as log:
    result=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT)
raise SystemExit(result.returncode)
'@ | python - $Offline
    if ($LASTEXITCODE -ne 0) { throw 'Production build/lint failed; inspect build/production-candidate/build.log' }
    & node tools/verify_billing_contract.mjs --production-candidate --live
    if ($LASTEXITCODE -ne 0) { throw 'Compiled production receipt contract failed' }
    if ($UnsignedOnly) {
        & python tools/production_candidate_evidence.py --record --unsigned
        if ($LASTEXITCODE -ne 0) { throw 'Unsigned production APK inspection failed' }
        return
    }
    $credentialTask = Import-Clixml -LiteralPath (Join-Path $signingTask 'credentials.clixml')
    if ($credentialTask.UserName -ne 'dishnest-release') { throw 'Unexpected publisher alias' }
    $env:DISHNEST_STORE_PASSWORD = $credentialTask.GetNetworkCredential().Password
    $env:DISHNEST_KEY_PASSWORD = $env:DISHNEST_STORE_PASSWORD
    & (Join-Path $sdkTask 'apksigner.bat') sign --ks (Join-Path $signingTask 'dishnest-release.jks') --ks-key-alias dishnest-release --ks-pass env:DISHNEST_STORE_PASSWORD --key-pass env:DISHNEST_KEY_PASSWORD --out (Join-Path $outputTask 'DishNest-0.1.0-production.apk') (Join-Path $outputTask 'app/outputs/apk/release/app-release-unsigned.apk')
    if ($LASTEXITCODE -ne 0) { throw 'Production signing failed' }
    & python tools/production_candidate_evidence.py --record
    if ($LASTEXITCODE -ne 0) { throw 'Production APK inspection failed' }
} finally {
    $env:JAVA_HOME = $previousJavaTask
    $env:DISHNEST_STORE_PASSWORD = $previousStoreTask
    $env:DISHNEST_KEY_PASSWORD = $previousKeyTask
    $env:DISHNEST_KEYSTORE = $previousKeystoreTask
    $env:DISHNEST_KEY_ALIAS = $previousAliasTask
    Pop-Location
}
