param([string]$Compiler = 'iscc.exe')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
python -m PyInstaller --clean --noconfirm --windowed --onedir --name Vault --icon Vault.ico --add-data "Vault.ico;." --add-data "vault-art.png;." --add-data "inventory.npz;." --add-data "layout.npz;." --add-data "pages.npz;." --add-data "slots.json;." Vault.pyw
if ($LASTEXITCODE) {throw "Application build failed"}
$test = Start-Process -FilePath "$PSScriptRoot\dist\Vault\Vault.exe" -ArgumentList '--self-test' -WindowStyle Hidden -PassThru -Wait
if ($test.ExitCode) {throw "Self-test failed"}
& $Compiler Vault.iss
if ($LASTEXITCODE) {throw "Installer build failed"}
