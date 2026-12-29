# Run after installing the exact candidate in a disposable test environment.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Installer,
    [string]$InstallDir="$env:LOCALAPPDATA\DocForge",
    [string]$ExpectedSignerThumbprint,
    [string]$Manifest="src-tauri/engine/DEPENDENCIES.json"
)
$ErrorActionPreference='Stop'
$failures=[Collections.Generic.List[string]]::new()
$engine=(Resolve-Path -LiteralPath (Join-Path $InstallDir engine)).Path
$installedManifest=Join-Path $engine DEPENDENCIES.json
if((Get-FileHash -LiteralPath $installedManifest).Hash -ne (Get-FileHash -LiteralPath $Manifest).Hash){
    throw 'Installed inventory differs from the reference build'
}
$data=Get-Content -LiteralPath $Manifest -Raw|ConvertFrom-Json -AsHashtable
$seen=0
$runtimeCopies=@()
foreach($file in Get-ChildItem $engine -File -Recurse -Force){
    $name=[IO.Path]::GetRelativePath($engine,$file.FullName).Replace('\','/')
    if($name -eq 'DEPENDENCIES.json'){continue}
    if($name -match '^forge/_internal/(pikepdf|tesserocr)\.libs/msvcp140-[a-f0-9]{32}\.dll$'){
        $runtimeCopies+=$Matches[1]
        if((Get-FileHash -LiteralPath $file.FullName).Hash -ne (Get-FileHash "$env:WINDIR\System32\msvcp140.dll").Hash){
            $failures.Add("Runtime mismatch $name")
        }
        continue
    }
    if(!$data.sha256.Contains($name)){ $failures.Add("Unexpected engine file $name"); continue }
    if((Get-FileHash -LiteralPath $file.FullName).Hash -ne $data.sha256[$name]){
        $failures.Add("Digest mismatch $name")
    }
    $seen++
}
if(($runtimeCopies|Sort-Object) -join ',' -ne 'pikepdf,tesserocr'){$failures.Add('Expected the two local runtime copies')}
if($seen -ne $data.sha256.Count){$failures.Add('Missing engine files')}
"Checked $seen engine files"
"Installer SHA-256 $((Get-FileHash -LiteralPath $Installer).Hash)"
foreach($path in $Installer,(Join-Path $InstallDir 'docforge.exe'),(Join-Path $engine 'forge/forge.exe')){
    $sig=Get-AuthenticodeSignature -LiteralPath $path
    if($sig.Status -ne 'Valid' -or !$sig.TimeStamperCertificate){
        $failures.Add("Missing trusted timestamped signature on $(Split-Path $path -Leaf) ($($sig.Status))")
    } elseif(!$ExpectedSignerThumbprint -or $sig.SignerCertificate.Thumbprint -ne $ExpectedSignerThumbprint){
        $failures.Add("Expected signer not established for $(Split-Path $path -Leaf)")
    }
}
try {
    $scanners=@((New-Object -ComObject WIA.DeviceManager).DeviceInfos |Where-Object Type -eq 1)
    if(!$scanners.Count){$failures.Add('No scanner available for physical WIA verification')}
} catch { $failures.Add('WIA device enumeration failed') }
if($failures.Count){throw ($failures -join [Environment]::NewLine)}
'Automated local prerequisites passed. Review actual scan, certificate trust, licensing and CI records separately.'
