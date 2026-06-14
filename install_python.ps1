# PowerShell Script to install Python 3.11 silently for the current user
# Does not require Administrator elevation

$url = "https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe"
$installer = "python-3.11.9-amd64.exe"

Write-Host "1. Downloading Python 3.11 Installer..." -ForegroundColor Cyan
Invoke-WebRequest -Uri $url -OutFile $installer

Write-Host "2. Running installer silently..." -ForegroundColor Cyan
Write-Host "This will install Python and Tkinter for the current user. Please wait a moment..." -ForegroundColor Yellow

# Start the installer silently with PrependPath and Tkinter/pip support
$process = Start-Process -FilePath $installer -ArgumentList "/quiet InstallAllUsers=0 PrependPath=1 Include_pip=1 Include_tcltk=1" -Wait -PassThru

if ($process.ExitCode -eq 0) {
    Write-Host "Python 3.11 installed successfully!" -ForegroundColor Green
} else {
    Write-Host "Installer finished with exit code: $($process.ExitCode)" -ForegroundColor Red
}

Write-Host "3. Cleaning up installer file..." -ForegroundColor Cyan
Remove-Item $installer

# Re-read path environment variables
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","User") + ";" + [System.Environment]::GetEnvironmentVariable("Path","Machine")
Write-Host "Setup completed! Testing Python installation:" -ForegroundColor Cyan
& python --version
