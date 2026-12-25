# Interactive publisher-only handoff. No secrets on stdout, disk, or the clipboard.
param([switch]$SelfTest)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
if ($SelfTest) {
    $secret=ConvertTo-SecureString 'sample for form self-test only' -AsPlainText -Force
} else {
    $folder=Join-Path $env:LOCALAPPDATA 'DishNest\publisher-private\.local-signing'
    if (!(Test-Path -LiteralPath $folder)) {
        $folder=Join-Path $env:LOCALAPPDATA 'Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\DishNest\publisher-private\.local-signing'
    }
    $secret=Import-Clixml -LiteralPath (Join-Path $folder 'recovery-password.clixml')
}
if ($secret -isnot [Security.SecureString]) {throw 'Expected a Windows-protected recovery password.'}
$form=[Windows.Forms.Form]::new()
$form.Text='DishNest | Private signing recovery'
$form.StartPosition='CenterScreen'
$form.FormBorderStyle='FixedDialog'
$form.MaximizeBox=$false
$form.MinimizeBox=$false
$form.ClientSize=[Drawing.Size]::new(640,395)
$form.Font=[Drawing.Font]::new('Segoe UI',10)
function Add-DishNestControl($Control,[int]$X,[int]$Y,[int]$Width,[int]$Height,[string]$Label) {
    $Control.SetBounds($X,$Y,$Width,$Height)
    $Control.Text=$Label
    $form.Controls.Add($Control)
}
Add-DishNestControl ([Windows.Forms.Label]::new()) 24 20 590 87 'Save the backup password in a trusted password manager you can access without this PC. It unlocks DishNest-release.p12. Only reveal it in private. Do not send it in chat or save it next to the backup.'
$show=[Windows.Forms.Button]::new()
Add-DishNestControl $show 24 105 235 36 'Reveal for 30 seconds'
$display=[Windows.Forms.Label]::new()
$display.Font=[Drawing.Font]::new('Consolas',12)
Add-DishNestControl $display 24 157 594 32 'Password hidden'
Add-DishNestControl ([Windows.Forms.Label]::new()) 24 200 590 39 'To check the saved entry, paste or type it below from your password manager.'
$entry=[Windows.Forms.TextBox]::new()
$entry.UseSystemPasswordChar=$true
$entry.MaxLength=128
Add-DishNestControl $entry 24 243 590 30 ''
$check=[Windows.Forms.Button]::new()
Add-DishNestControl $check 24 287 240 38 'Check saved password'
$close=[Windows.Forms.Button]::new()
Add-DishNestControl $close 500 287 114 38 'Close'
$result=[Windows.Forms.Label]::new()
Add-DishNestControl $result 24 342 590 42 ''
$timer=[Windows.Forms.Timer]::new()
$timer.Interval=30000
$timeout=[Windows.Forms.Timer]::new()
$timeout.Interval=600000
function Hide-DishNestPassword {
    $display.Text='Password hidden'
    $timer.Stop()
}
$timer.Add_Tick({ Hide-DishNestPassword })
$form.Add_Deactivate({ Hide-DishNestPassword })
$timeout.Add_Tick({ $form.Close() })
$close.Add_Click({ $form.Close() })
$show.Add_Click({
    $display.Text=[Net.NetworkCredential]::new('',$secret).Password
    $timer.Stop()
    $timer.Start()
})
$check.Add_Click({
    Hide-DishNestPassword
    if ([string]::Equals($entry.Text,[Net.NetworkCredential]::new('',$secret).Password,[StringComparison]::Ordinal)) {
        $result.Text='Password matches. Keep the saved entry separate from the backup.'
        $form.Tag='matched'
    } else {
        $result.Text='No match. Check the full password and try again.'
    }
    $entry.Clear()
})
if ($SelfTest) {
    $form.Add_Shown({
        $show.PerformClick()
        $entry.Text=$display.Text
        $check.PerformClick()
        $form.Close()
    })
}
try {
    $timeout.Start()
    [void]$form.ShowDialog()
    if ($SelfTest -and $form.Tag -ne 'matched') {throw 'Self-test failed.'}
    if ($form.Tag -eq 'matched') {Write-Output 'Entry matched. Independent storage and other-machine recovery still require publisher verification.'}
} finally {
    $display.Text=''
    $entry.Clear()
    $timer.Dispose()
    $timeout.Dispose()
    $form.Dispose()
    $secret.Dispose()
}
