# Installs Porelo Control Tower on 64-bit Windows for your account: downloads the newest build, checks it and adds it to
# the Start menu. Only the first time on a computer it asks for an administrator, for one thing: to trust the
# certificate the app is signed with. The site serves it:
#
#     irm https://porelo-ai.github.io/install-windows.ps1 | iex
#
# For Windows PowerShell 5.1 and PowerShell 7. All of it is in a function called on the last line, so a download cut off
# runs nothing. It never calls exit, which would close your window.

function Install-PoreloControlTower {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue' # Windows PowerShell downloads many times slower while it draws a bar.
    $PSNativeCommandUseErrorActionPreference = $false

    $from = 'https://fuinorg.jfrog.io/artifactory/porelo-dist-windows/snapshots'
    $page = 'https://porelo-ai.github.io/frontend/windows/'
    # The project's own certificate, as the page above names it.
    $thumbprint = '8BD1F34465EDC9B11A162B39C6644231851DEE24'
    $certificateSha256 = '6641c3c28749e532120ff7b76da057cab1987e984d13b1624504376bbb93498b'
    $trusted = "Cert:\LocalMachine\TrustedPeople\$thumbprint"

    function Get-Sha256($path) {
        (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
    }

    # Runs a program and returns whether it succeeded, its output shown only when it did not.
    function Test-Program($program, [string[]] $arguments, [switch] $quiet) {
        $ErrorActionPreference = 'Continue' # Else Windows PowerShell ends at the first line on standard error.
        $said = & $program @arguments 2>&1 | ForEach-Object {
            if ($_ -is [Management.Automation.ErrorRecord]) { $_.Exception.Message } else { $_ }
        }
        $succeeded = $LASTEXITCODE -eq 0
        if (-not $succeeded -and -not $quiet) { $said | Where-Object { $_ } | ForEach-Object { Write-Host $_ } }
        $succeeded
    }

    $folder = $null
    try {
        if ($env:OS -ne 'Windows_NT') {
            throw 'This script is for Windows. For other computers see https://porelo-ai.github.io'
        }
        # The computer's own kind, whatever kind of PowerShell this is.
        $machine = 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Environment'
        if ((Get-ItemProperty -Path $machine).PROCESSOR_ARCHITECTURE -ne 'AMD64') {
            throw 'Porelo Control Tower needs 64-bit Windows on an Intel or AMD processor (x64).'
        }
        # The MinVersion of the package's manifest.
        if ([Environment]::OSVersion.Version -lt [version] '10.0.19041') {
            throw 'This Windows is too old. Porelo Control Tower needs Windows 10 version 2004 or newer, or Windows 11.'
        }

        try { $listing = (Invoke-WebRequest -UseBasicParsing -Uri "$from/").Content }
        catch { throw "The list of versions could not be read from $from/. Try again later." }
        # By each number of the version, so build 583 comes after build 99.
        $newest = [regex]::Matches($listing, 'href="(\d+\.\d+\.\d+)(?:%7[Ee]|~)snapshot\.(\d+)/"') |
            Sort-Object { [version] "$($_.Groups[1].Value).$($_.Groups[2].Value)" } | Select-Object -Last 1
        if (-not $newest) { throw "No version was found at $from/." }
        $version = "$($newest.Groups[1].Value)~snapshot.$($newest.Groups[2].Value)"
        $name = "porelo-frontend-$version-windows-x64"

        # Only ever a folder this run made, since it is deleted when a check fails.
        $path = Join-Path (Join-Path $HOME 'Downloads') "porelo-control-tower-$version"
        $number = 1
        $free = $path
        while (Test-Path -LiteralPath $free) { $number++; $free = "$path-$number" }
        New-Item -ItemType Directory -Path $free | Out-Null
        $folder = $free

        Write-Host "Downloading Porelo Control Tower $version, about 75 MB"
        foreach ($file in "$name.msix", 'porelo-msix.cer', 'SHA256SUMS', "$name.sigstore.json") {
            try { Invoke-WebRequest -UseBasicParsing -Uri "$from/$version/$file" -OutFile (Join-Path $folder $file) }
            catch { throw "$file could not be downloaded. Try again later." }
        }
        $app = Join-Path $folder "$name.msix"
        $certificateFile = Join-Path $folder 'porelo-msix.cer'

        Write-Host 'Checking the download'
        $published = @(Get-Content -LiteralPath (Join-Path $folder 'SHA256SUMS') | ForEach-Object {
                if ($_ -match '^([0-9a-f]{64}) [ *](.+)$' -and $Matches[2] -eq "$name.msix") { $Matches[1] }
            })
        if ($published.Count -ne 1) { throw 'SHA256SUMS does not name the app. Do not use this download.' }
        if ((Get-Sha256 $app) -ne $published[0]) { throw 'The app is not the file that was published. Try again.' }

        # Read once, and from here on only these bytes are used, so nothing can change the file in between.
        $bytes = [IO.File]::ReadAllBytes($certificateFile)
        $certificate = New-Object Security.Cryptography.X509Certificates.X509Certificate2 -ArgumentList (, $bytes)
        $hash = [Security.Cryptography.SHA256]::Create().ComputeHash($bytes)
        if ([BitConverter]::ToString($hash).Replace('-', '') -ne $certificateSha256 -or
            $certificate.Thumbprint -ne $thumbprint) {
            throw "The certificate is not Porelo's. Do not use this download."
        }
        # Whether Windows trusts the certificate is not asked here: it does not yet, the first time.
        $signature = Get-AuthenticodeSignature -LiteralPath $app
        if ("$($signature.Status)" -in 'HashMismatch', 'NotSigned' -or -not $signature.SignerCertificate -or
            $signature.SignerCertificate.Thumbprint -ne $thumbprint) {
            throw "The app is not signed with Porelo's certificate. Do not use this download."
        }
        $gh = Get-Command gh -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($gh -and (Test-Program $gh.Source 'attestation', 'verify', '--help' -quiet)) {
            $proof = Join-Path $folder "$name.sigstore.json"
            if (-not (Test-Program $gh.Source 'attestation', 'verify', $app, '--repo', 'porelo-ai/porelo-frontend',
                    '--bundle', $proof)) {
                throw "It is not proven that Porelo's own build made the app. Do not use this download."
            }
        }
        else {
            Write-Host ("Left out: the check that Porelo's own build made the app. " +
                "It needs GitHub's command line, gh 2.49 or newer.")
        }

        $powershell = Join-Path ([Environment]::SystemDirectory) 'WindowsPowerShell\v1.0\powershell.exe'
        if (-not (Test-Path $trusted)) {
            Write-Host ''
            Write-Host 'Windows installs the app only when this computer trusts the certificate it is signed with.'
            Write-Host "It is the Porelo project's own, CN=porelo.ai, thumbprint $thumbprint."
            Write-Host 'Windows now asks for an administrator, to add this one certificate to "Trusted People" of this'
            Write-Host 'computer. From then on it accepts every app signed with that certificate. Nothing else is changed.'
            # The certificate itself goes along, not its file, which another program could swap before it is read.
            $import = "`$c = [Security.Cryptography.X509Certificates.X509Certificate2]::new(" +
                "[byte[]] [Convert]::FromBase64String('$([Convert]::ToBase64String($bytes))')); " +
                "`$s = [Security.Cryptography.X509Certificates.X509Store]::new('TrustedPeople', 'LocalMachine'); " +
                "`$s.Open('ReadWrite'); `$s.Add(`$c); `$s.Close()"
            $refused = 'The certificate was not trusted, so the app was not installed. Without an administrator, use ' +
                "the ZIP, which needs none: $page"
            try {
                $asked = Start-Process -FilePath $powershell -Verb RunAs -WindowStyle Hidden -PassThru `
                    -ArgumentList "-NoProfile -NonInteractive -Command `"$import`""
            }
            catch { throw $refused }
            # An administrator's process may refuse to be waited for from another account; the certificate tells.
            try { $asked.WaitForExit() } catch { Write-Host 'Waiting for the certificate' }
            for ($tries = 0; $tries -lt 60 -and -not (Test-Path $trusted); $tries++) { Start-Sleep -Milliseconds 500 }
            if (-not (Test-Path $trusted)) { throw $refused }
        }

        Write-Host 'Installing Porelo Control Tower'
        # By Windows PowerShell also from PowerShell 7, which cannot run this command itself on every Windows.
        $add = "`$ErrorActionPreference = 'Stop'; `$ProgressPreference = 'SilentlyContinue'; " +
            "Add-AppxPackage -Path '$($app.Replace("'", "''"))'"
        if (-not (Test-Program $powershell '-NoProfile', '-NonInteractive', '-Command', $add)) {
            throw 'Windows did not install the app. If Porelo Control Tower is open, close it and try again.'
        }
        Write-Host ''
        Write-Host 'Porelo Control Tower is in the Start menu.'
        Write-Host "The download is no longer needed: $folder"
        Write-Host "What comes next: $page"
    }
    catch {
        if ($folder) {
            Remove-Item -LiteralPath $folder -Recurse -Force -ErrorAction SilentlyContinue
            Write-Host 'The download was deleted.'
        }
        Write-Host $_.Exception.Message -ForegroundColor Red
    }
}

Install-PoreloControlTower
