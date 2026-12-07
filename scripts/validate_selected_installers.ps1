param([Parameter(Mandatory)][ValidateSet('custom-nsis','official','both')][string]$Engine,[Parameter(Mandatory)][string]$OutputDir)
$ErrorActionPreference='Stop'
$expected = @(
  if ($Engine -in @('custom-nsis','both')) { @{ File=$env:CUSTOM_INSTALLER_FILE; Sha=$env:CUSTOM_INSTALLER_SHA; Engine='custom-nsis' } }
  if ($Engine -in @('official','both')) { @{ File=$env:OFFICIAL_INSTALLER_FILE; Sha=$env:OFFICIAL_INSTALLER_SHA; Engine='official' } }
)
$root=(Get-Item -LiteralPath $OutputDir).FullName
$seen=@{}
foreach ($item in $expected) {
  if (-not $item.File -or $item.Sha -notmatch '^[a-fA-F0-9]{64}$') { throw "Missing installer output or checksum for $($item.Engine)" }
  $file=Get-Item -LiteralPath $item.File
  if ($file.DirectoryName -ine $root -or $file.Name -notmatch ('_'+[regex]::Escape($item.Engine)+'-b1r3\.paf\.exe$')) { throw "Unexpected installer path or engine: $($file.FullName)" }
  if ($seen.ContainsKey($file.Name)) { throw 'Duplicate installer path' }
  $seen[$file.Name]=$true
  & "$PSScriptRoot/validate_installer.ps1" -Installer $file.FullName -ExpectedSha $item.Sha
}
$actual=@(Get-ChildItem -LiteralPath $root -File -Filter '*.paf.exe')
if ($actual.Count -ne $expected.Count) { throw 'Unexpected installer count' }
foreach ($file in $actual) { if (-not $seen.ContainsKey($file.Name)) { throw 'Unexpected extra installer' } }
