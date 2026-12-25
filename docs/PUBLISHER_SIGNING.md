# DishNest publisher signing

O. Bankole explicitly authorized creation of the permanent release key on 19 October 2026. `tools/sign_publisher_release.ps1` initially created it in the Git-ignored `.local-signing` directory, then moved it with hash verification to `%LOCALAPPDATA%/DishNest/publisher-private/.local-signing` on NTFS. The project drive is exFAT and cannot enforce ACLs. The directory permits only the current Windows account and SYSTEM. The key password is generated from 48 random bytes and stored as a Windows DPAPI-encrypted PSCredential, never in Git, APKs, source archives or command-line arguments. The alias is `dishnest-release`.

The script refuses a partial setup and refuses a certificate change when prior evidence exists. Run it again to sign a newly verified unsigned build with the same key. It checks current build provenance, APK signature, certificate identity, 16 KB ZIP alignment and equality of every original ZIP payload. `tools/publisher_evidence.py` independently repeats the binary checks during packaging. Public fingerprint, validity and APK hashes are recorded in `artifacts/publisher-signing.json`.

## Encrypted recovery copy, 25 December 2026

A separate local NTFS disk holds a PKCS#12 copy of the original signing key. Access to the directory is limited to the publisher's current Windows account and SYSTEM. The original JKS, alias, certificate and signing configuration remain unchanged. Only the [sanitized recovery report](../artifacts/publisher-recovery.json) belongs in version control. Never commit, upload or send a keystore or its password.

The encrypted copy uses its own randomly generated password. Its Windows DPAPI-protected credential is kept beside the original signing material on the system disk. **Losing the Windows account can make both credentials inaccessible.** Save the recovery password in an independent password manager before relying on the backup. Do not share it in chat or use terminal commands that print it.

### Publisher handoff

1. On the original Windows computer, in a private session without screen sharing, run the following from the project root.

```powershell
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File .\tools\save_recovery_password.ps1
```

2. Reveal the password temporarily, save it in a password manager available without this computer, then check the saved entry in the window. The window hides the password when focus changes. A match confirms the entry, without establishing that a password manager will be available after device loss.
3. Verify the protected copy on this Windows computer with the saved DPAPI credential using the command below. It uses an independent Java process and Windows ephemeral import. Both sign and verify a challenge against the pinned publisher identity. Wrong-password rejection is also checked.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\recover_publisher.ps1 -Action VerifySaved
```

### Local signing drill

On 25 December the Android SDK signed a temporary copy of the verified unsigned version 5 production build using only the recovery PKCS#12 file for signing. The certificate matched and the [recovered APK](../artifacts/recovered-signing-test.json) had the exact SHA-256 of the original signed production APK. The temporary output was removed. This local drill used the original machine to retrieve the recovery password.

To repeat it from the project root, run `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\test_recovered_signing.ps1` on the original computer. It checks current build evidence first and fails if Android reports a different signing identity or the APK bytes change.

### Independent recovery drill still required

Use a trusted second Windows machine with JDK 17 and Windows PowerShell 5.1. Copy only the encrypted `DishNest-release.p12` to a new top-level local NTFS directory. Make sure only that machine's recovery account and SYSTEM have access, including inherited permissions on the file. Keep the source protected. No original JKS or DPAPI credential should be used in this drill. Run the following from a verified checkout and enter the independently saved password at the masked prompt. Adjust the folder and JDK paths for that computer.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\tools\recover_publisher.ps1 -Action Verify -RecoveryFolder C:\DishNest-Recovery -JavaHome "C:\Program Files\Microsoft\jdk-17.0.20.101-hotspot"
```

The verifier does not install a certificate or modify the app. Keep the outcome, date and public certificate fingerprint with the release records. A failure must not trigger generation of a new signing key. The recovery password unlocks the PKCS#12 copy only. Do not point the normal JKS signing controller at it or create a new identity in an empty folder.

## Hardware limitation

The connected Fire has `com.dishnest.app` signed with the Android debug certificate. Its certificate differs from the new permanent publisher certificate. Android cannot update that installation with the publisher-signed APK. Read-only inspection is recorded in `artifacts/publisher-device-compatibility.json`; the ordinary app was neither uninstalled nor cleared.

The isolated QA package passed its current smoke and timer checks separately. Those tests do not approve the exact publisher-signed production APK. A clean compatible device, or a publisher-approved data-preserving migration and removal of the debug installation, is still needed. The normal local publisher build disables purchases. The separate production candidate enables Amazon billing and has its own hardware and billing requirements. The Amazon public draft contains the earlier version 4 upload.

## Recovery verification on the existing Fire

On 19 October the current user's persistent files were read twice without launching or stopping the ordinary app, compared for equality, archived in memory and encrypted with Windows DPAPI CurrentUser. The encrypted archive and a hash-verified copy of the original debug APK are under `%LOCALAPPDATA%/DishNest/publisher-private/fire-recovery` on NTFS, restricted to this Windows user and SYSTEM. This recovery copy is machine/account-bound, not a portable backup. No customer file contents, account identifiers or private file hashes are committed.

`python tools/check_fire_recovery.py` decrypts the latest archive in memory, requires an exact match to the ordinary app's current persistent files, and restores each file into a newly generated private cache directory of `com.dishnest.app.qa`. The original app is never launched, stopped, installed, cleared or uninstalled. Every transferred byte is read back and compared. A small Java probe then opens the copied database using the Fire's native SQLite implementation and requires `PRAGMA integrity_check` to pass. The original persistent files are compared again afterward. The device run passed for all five currently present files. Private diagnostic copies remain inside QA cache; they are not exported to shared storage. The generic archive limits and path checks do not make this an importer for arbitrary untrusted archives.

This proves private-file recovery into an isolated writable sandbox, **not restoration into the non-debuggable Amazon APK**. Android-managed keystore entries, permissions, alarms and notification settings are outside that archive. The current built-in kitchen importer also omits timers and app preferences. Do not remove the original installation on the strength of this diagnostic alone. Keeping the Amazon build with migrated data requires a separately verified import path; temporarily testing Amazon and returning to the original app requires a reviewed rollback procedure before removal.

The publisher subsequently explicitly chose **temporary Amazon testing followed by original-app/data restoration**. `tools/fire_temporary_lat.py prepare` bound the encrypted archive, original APK, one-device identity and captured permission/app-operation settings into an ACL-protected local plan. Only then was the original debug installation removed. The native Amazon Appstore delivered its separately signed release; `record-lat` verified its installer, non-debuggable package/version, signature and reviewed LAT verifier binding before recording the exact temporary APK. The Amazon certificate independently matched the console.

After targeted release and monthly purchase tests, `python tools/fire_temporary_lat.py restore` removed that exact recorded Amazon APK, installed the protected original APK, stopped it before raw-file restoration, copied every backed-up persistent file using the verified base64 transport, and read each file back. APK identity, the complete persistent-file map, captured runtime permissions and app-operation modes all matched. A second isolated recovery/native SQLite check on the restored data passed. The original app was left unlaunched so its final bytes remain exactly those captured before testing. `artifacts/fire-amazon-lat-qa.json` records completion without private contents or device/account identifiers. The encrypted backup and original APK remain protected locally. This completed temporary rollback is not a permanent migration into the Amazon build or a portable signing-key recovery test.

The publisher-signed billing-disabled release described above remains distinct from the billing-enabled private LAT candidate documented in `AMAZON_LAT.md`. Private LAT has been submitted; public release has not.

## Production preparation follow-up — 3 December

The original signing folder was located in Codex's redirected Windows storage under `%LOCALAPPDATA%/Packages/OpenAI.Codex_2p2nqsd0c76g0/LocalCache/Local/DishNest/publisher-private/.local-signing`. Its parent still has protected inheritance and its signing ACL allows only this Windows account and SYSTEM. No replacement key was generated or existing key moved. The production preparation controller recognizes that location or accepts an explicit protected publisher folder. See [PRODUCTION_BILLING_APK.md](PRODUCTION_BILLING_APK.md) for the separate enabled production candidate and its independent verification. This does not close portable recovery or exact production hardware approval.

30 October profile recovery: the owner profile no longer had DishNest installed, while another Fire profile retained the exact protected original APK. Its binary was compared with the recovery APK before enabling that existing package only for the owner. All five owner private files, captured permissions and app-operation modes were restored and verified; isolated byte-exact restoration and native SQLite integrity passed again. No other profile was uninstalled or reset. The recovery controller now inventories profiles, refuses unknown other-profile binaries and global removal of a package used by another profile, and limits fresh recovery installs to owner user 0. Eight recovery archive/profile tests pass. This does not authorize removing the other profile to install the differently signed Amazon build.
