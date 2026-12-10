# Rebuilds the server's collision (vmaps) and walking (mmaps) data so the world server knows Valemont Manor, its stone
# bridge and the new land. Run from AzerothSolo\VALEMONT-COLLISION.bat with the game and the server closed.
#
# Why the extra steps: the CMaNGOS extractor only reads numbered patches (patch.MPQ, patch-2 .. patch-99.MPQ), and the
# manor lives in patch-V.MPQ. So patch-V is copied to patch-99.MPQ for the run and removed again afterwards.
# What it changes (with backups):
#   server\data\vmaps                -> rebuilt for every map (the ORIGINAL folder is kept once as vmaps.before-valemont;
#                                       on later runs the previous manor build is replaced - it can always be rebuilt)
#   server\data\mmaps\00048xx/49xx   -> the four manor tiles rebuilt (originals kept once as *.before-valemont, the
#                                       previous manor build as *.prev-valemont)
# It does NOT run ad.exe: the height maps (server\data\maps) hold the manor's hand-made terrain and must stay.
. (Join-Path $PSScriptRoot 'common.ps1')

$Log = Join-Path $Root 'valemont-collision.log'
Start-Transcript -Path $Log -Force | Out-Null
$temp = $null; $tempMade = $false; $data = $null
try {
    Write-Title 'Valemont Manor - server collision and walking data'
    $settings = Get-Settings; $wow = $settings.WowPath
    if (-not (Test-WowFolder $wow)) { throw 'WoW folder not found (settings.json). Run SETUP.bat once first.' }
    if (Get-Process -Name WoW -ErrorAction SilentlyContinue) { throw 'Close World of Warcraft first.' }
    Stop-GameServers

    $data = Join-Path (Split-Path (Find-ServerExe 'mangosd.exe') -Parent) 'data'
    $patchV = Join-Path $wow 'Data\patch-V.MPQ'
    if (-not (Test-Path $patchV)) { throw "patch-V.MPQ not found in $wow\Data" }

    # ---------------------------------------------------------------- room on the disk
    $drive = (Get-Item $data).PSDrive
    $freeGB = [math]::Round((Get-PSDrive $drive.Name).Free / 1GB, 1)
    Write-Step "Free space on $($drive.Name): $freeGB GB"
    if ($freeGB -lt 4) { throw "Needs about 4 GB free on drive $($drive.Name): (only $freeGB GB). Free some space and run it again." }

    # ---------------------------------------------------------------- vmaps
    $temp = Join-Path $wow 'Data\patch-99.MPQ'
    if (Test-Path $temp) { throw "$temp already exists - it is not ours, so the script stops rather than touch it." }
    Copy-Item $patchV $temp; $tempMade = $true
    Write-Ok 'patch-V.MPQ copied to patch-99.MPQ for the extractor (removed again at the end)'

    $work = Join-Path $data 'valemont_work'
    if (Test-Path $work) { Remove-Item -Recurse -Force $work }
    New-Item -ItemType Directory -Force $work | Out-Null
    Write-Step 'Extracting line-of-sight data from the client (10-20 minutes)...'
    $vx = Find-ServerExe 'vmap_extractor.exe'
    Push-Location $work
    & $vx -d (Join-Path $wow 'Data') -o "$work" | Out-Host
    $code = $LASTEXITCODE; Pop-Location
    if ($code -ne 0) { throw "vmap_extractor failed (code $code)." }
    $bld = Join-Path $work 'Buildings'
    $found = @(Get-ChildItem $bld -File | Where-Object { $_.Name -match 'valemont|plaguelandsbridge' } | ForEach-Object Name)
    Write-Ok ("Extracted. Valemont models found: " + ($(if ($found) { $found -join ', ' } else { 'NONE' })))
    if (-not ($found -match 'valemont')) { throw 'The manor was not picked up by the extractor - nothing was changed. Send valemont-collision.log to Claude.' }

    Write-Step 'Assembling vmaps (a few minutes)...'
    $newV = Join-Path $work 'vmaps'; New-Item -ItemType Directory -Force $newV | Out-Null
    $va = Find-ServerExe 'vmap_assembler.exe'
    & $va $bld $newV | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "vmap_assembler failed (code $LASTEXITCODE)." }
    if (-not (Test-Path (Join-Path $newV '000.vmtree'))) { throw 'vmap_assembler produced no 000.vmtree - nothing was changed.' }
    $tileV = Join-Path $newV '000_33_49.vmtile'
    $txt = if (Test-Path $tileV) { [System.Text.Encoding]::ASCII.GetString([System.IO.File]::ReadAllBytes($tileV)).ToLower() } else { '' }
    $hasManor = $txt.Contains('valemontmanor'); $hasBridge = $txt.Contains('plaguelandsbridge')
    Write-Ok "Manor tile check: manor $(if ($hasManor) {'yes'} else {'NO'}), stone bridge $(if ($hasBridge) {'yes'} else {'NO'})"
    if (-not ($hasManor -and $hasBridge)) { throw 'The new tile does not hold the manor and the bridge - the old vmaps were kept. Send valemont-collision.log to Claude.' }

    $oldV = Join-Path $data 'vmaps'; $bakV = Join-Path $data 'vmaps.before-valemont'
    if (-not (Test-Path $bakV)) {
        if (Test-Path $oldV) { Rename-Item $oldV (Split-Path $bakV -Leaf) }
        $note = "the originals are in $(Split-Path $bakV -Leaf)"
    } else {
        # the originals are already kept: the current folder is an earlier manor build, replaced (disk space)
        if (Test-Path $oldV) { Remove-Item -Recurse -Force $oldV }
        $note = "the previous manor build replaced; the originals are still in $(Split-Path $bakV -Leaf)"
    }
    Move-Item $newV $oldV
    Write-Ok "vmaps replaced ($note)"
    Remove-Item -Recurse -Force $bld -ErrorAction SilentlyContinue

    # ---------------------------------------------------------------- mmaps: the four manor tiles
    $mm = Find-ServerExe 'MoveMapGen.exe'
    $cfg = Join-Path $PSScriptRoot 'config.json'; $off = Join-Path $PSScriptRoot 'offmesh.txt'
    $mdir = Join-Path $data 'mmaps'
    foreach ($t in @(@(33, 48), @(34, 48), @(33, 49), @(34, 49))) {
        $x = $t[0]; $y = $t[1]; $name = '000{0:D2}{1:D2}.mmtile' -f $y, $x; $file = Join-Path $mdir $name
        # moved away (the builder skips tiles that exist): the original once as .before-valemont, later builds as .prev-valemont
        if (Test-Path $file) { if (Test-Path "$file.before-valemont") { Move-Item -Force $file "$file.prev-valemont" } else { Move-Item -Force $file "$file.before-valemont" } }
        $before = [datetime]::MinValue
        Write-Step "Building walking data for tile $x,$y ($name)..."
        Push-Location $data
        & $mm 0 --tile "$x,$y" --silent --configInputPath "$cfg" --offMeshInput "$off" --workdir "$($data -replace '\\', '/')/" | Out-Host
        $code = $LASTEXITCODE; Pop-Location
        if ($code -ne 0) { throw "MoveMapGen failed on tile $x,$y (code $code)." }
        if ((Test-Path $file) -and (Get-Item $file).LastWriteTime -gt $before) { Write-Ok "$name built ($((Get-Item $file).Length) bytes)" }
        else {
            $alt = Get-ChildItem $mdir -Filter '000*.mmtile' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
            Write-Warn2 "$name was not written; newest tile file is $($alt.Name) - send valemont-collision.log to Claude."
            $back = if (Test-Path "$file.prev-valemont") { "$file.prev-valemont" } else { "$file.before-valemont" }
            if (Test-Path $back) { Copy-Item -Force $back $file; Write-Warn2 "$name put back as it was." }
        }
    }

    # ---------------------------------------------------------------- what the server will use
    $conf = Get-ChildItem -Recurse -File $ServerDir -Filter mangosd.conf | Select-Object -First 1
    if ($conf) {
        Write-Step 'Server settings (mangosd.conf):'
        Get-Content $conf.FullName | Where-Object { $_ -match '^\s*(vmap\.enableLOS|vmap\.enableHeight|mmap\.enabled)\s*=' } | ForEach-Object { Write-Host "      $_" }
    }
    Write-Host ''
    Write-Ok 'Done. Start the game with PLAY.bat as usual.'
}
catch {
    Write-Host ''
    Write-Host "  FAILED: $($_.Exception.Message)" -ForegroundColor Red
}
finally {
    if ($tempMade -and (Test-Path $temp)) { Remove-Item -Force $temp; Write-Host '  patch-99.MPQ removed again' -ForegroundColor Green }
    if ($data) { $w = Join-Path $data 'valemont_work'; if (Test-Path $w) { Remove-Item -Recurse -Force $w -ErrorAction SilentlyContinue } }
    Stop-Transcript | Out-Null
    Write-Host "  Log: $Log"
}
