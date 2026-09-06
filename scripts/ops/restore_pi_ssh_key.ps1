# Run in your own PowerShell window. Enter the Pi account password there only.
# Copies the existing PUBLIC key; never reads or transfers the private key.
$ErrorActionPreference = 'Stop'
$rigTarget = 'valle@cooking-pi'
$rigIdentity = Join-Path $env:USERPROFILE '.ssh\id_ed25519'
$rigPublicKeyPath = $rigIdentity + '.pub'
if (-not (Test-Path -LiteralPath $rigPublicKeyPath)) {
    throw "Existing public key missing: $rigPublicKeyPath"
}
$rigPublicKey = (Get-Content -LiteralPath $rigPublicKeyPath -Raw).Trim()
if ($rigPublicKey -notmatch '^ssh-ed25519 ([A-Za-z0-9+/]+={0,2})(\s.*)?$') {
    throw 'Expected one existing OpenSSH Ed25519 public key.'
}
# Keep only key type and key data, excluding comments from the remote command.
$rigKeyBody = 'ssh-ed25519 ' + $Matches[1]
$rigSshOptions = @('-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=10', '-o', 'ConnectionAttempts=1')
Write-Host 'This adds your existing laptop public key to the Pi account valle.'
Write-Host 'Enter the Pi password at the SSH prompt. Nothing appears while typing.'
$rigInstallCommand = "set -eu; umask 077; mkdir -p ~/.ssh; chmod 700 ~/.ssh; touch ~/.ssh/authorized_keys; chmod 600 ~/.ssh/authorized_keys; if ! grep -qxF '$rigKeyBody' ~/.ssh/authorized_keys; then printf '\n%s\n' '$rigKeyBody' >> ~/.ssh/authorized_keys; fi"
& ssh @rigSshOptions -o PreferredAuthentications=password,keyboard-interactive $rigTarget $rigInstallCommand
if ($LASTEXITCODE -ne 0) { throw 'Pi login/key installation failed; existing authorized keys were preserved.' }
Write-Host 'Checking login with the laptop key...'
& ssh @rigSshOptions -o BatchMode=yes -o IdentitiesOnly=yes -i $rigIdentity $rigTarget 'hostname; whoami'
if ($LASTEXITCODE -ne 0) { throw 'Key was submitted, but unattended login did not pass. Share the error, never your password.' }
Write-Host 'SUCCESS: laptop SSH key login to valle@cooking-pi works.'
