#!/usr/bin/env powershell
<#
.SYNOPSIS
    Install Dependencies for System Optimizer with Arduino Integration
    Compatible with RovoDev workflow

.DESCRIPTION
    This script installs all required dependencies:
    - Python packages via pip
    - Arduino CLI and libraries
    - Validates system requirements
    - Sets up development environment

.PARAMETER InstallArduino
    Install Arduino CLI and libraries (default: true)

.PARAMETER InstallPython
    Install Python packages (default: true)

.PARAMETER UpgradePackages
    Upgrade existing packages to latest versions

.PARAMETER DevMode
    Install additional development packages

.EXAMPLE
    .\install_dependencies.ps1
    Install all dependencies

.EXAMPLE
    .\install_dependencies.ps1 -DevMode
    Install with development packages
#>

[CmdletBinding()]
param(
    [switch]$InstallArduino = $true,
    [switch]$InstallPython = $true,
    [switch]$UpgradePackages = $false,
    [switch]$DevMode = $false
)

$ErrorActionPreference = "Stop"

function Write-Success { param([string]$Message) Write-Host "[SUCCESS] $Message" -ForegroundColor Green }
function Write-Error { param([string]$Message) Write-Host "[ERROR] $Message" -ForegroundColor Red }
function Write-Info { param([string]$Message) Write-Host "[INFO] $Message" -ForegroundColor Blue }
function Write-Progress { param([string]$Message) Write-Host "[PROGRESS] $Message" -ForegroundColor Cyan }

function Test-PythonInstallation {
    try {
        $pythonVersion = python --version 2>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Success "Python found: $pythonVersion"
            return $true
        }
    }
    catch {
        Write-Error "Python not found or not in PATH"
        return $false
    }
    return $false
}

function Install-PythonPackages {
    Write-Progress "Installing Python packages..."
    
    $upgradeFlag = if ($UpgradePackages) { "--upgrade" } else { "" }
    
    try {
        Write-Info "Installing requirements from requirements.txt..."
        python -m pip install $upgradeFlag -r requirements.txt
        
        if ($DevMode) {
            Write-Info "Installing development packages..."
            python -m pip install $upgradeFlag pytest black flake8 mypy
        }
        
        Write-Success "Python packages installed successfully"
        return $true
    }
    catch {
        Write-Error "Failed to install Python packages: $_"
        return $false
    }
}

function Install-ArduinoEnvironment {
    Write-Progress "Setting up Arduino environment..."
    
    try {
        # Use the Arduino build script to install CLI and libraries
        $buildScript = ".\scripts\arduino_build_deploy.ps1"
        
        if (Test-Path $buildScript) {
            Write-Info "Running Arduino setup..."
            & $buildScript -InstallLibraries -TestOnly
            
            if ($LASTEXITCODE -eq 0) {
                Write-Success "Arduino environment set up successfully"
                return $true
            } else {
                throw "Arduino setup failed"
            }
        } else {
            Write-Error "Arduino build script not found: $buildScript"
            return $false
        }
    }
    catch {
        Write-Error "Failed to set up Arduino environment: $_"
        return $false
    }
}

function Test-SerialPorts {
    Write-Progress "Testing serial port access..."
    
    try {
        python -c "import serial.tools.list_ports; ports = list(serial.tools.list_ports.comports()); print('Found ' + str(len(ports)) + ' serial ports')"
        Write-Success "Serial port access verified"
        return $true
    }
    catch {
        Write-Error "Serial port access test failed: $_"
        return $false
    }
}

function Show-Summary {
    Write-Host "`n" + "="*50 -ForegroundColor Cyan
    Write-Host "DEPENDENCY INSTALLATION SUMMARY" -ForegroundColor Cyan
    Write-Host "="*50 -ForegroundColor Cyan
    
    if ($InstallPython -and (Test-PythonInstallation)) {
        Write-Success "Python environment: Ready"
    }
    
    if ($InstallArduino) {
        Write-Success "Arduino environment: Ready"
    }
    
    Write-Host "`nNext steps:" -ForegroundColor Yellow
    Write-Host "1. Connect your Arduino Micro to a USB port" -ForegroundColor White
    Write-Host "2. Run: .\scripts\arduino_build_deploy.ps1" -ForegroundColor White
    Write-Host "3. Run: python system_optimizer.py" -ForegroundColor White
    Write-Host "="*50 -ForegroundColor Cyan
}

# Main execution
Write-Host "System Optimizer - Dependency Installation" -ForegroundColor Cyan
Write-Host "Compatible with RovoDev workflow" -ForegroundColor White
Write-Host ""

$success = $true

if ($InstallPython) {
    if (!(Test-PythonInstallation)) {
        Write-Error "Python not found. Please install Python 3.8+ first."
        $success = $false
    } else {
        if (!(Install-PythonPackages)) {
            $success = $false
        }
        
        if (!(Test-SerialPorts)) {
            Write-Warning "Serial port test failed - pyserial may not be properly installed"
        }
    }
}

if ($InstallArduino -and $success) {
    if (!(Install-ArduinoEnvironment)) {
        $success = $false
    }
}

if ($success) {
    Show-Summary
    Write-Success "All dependencies installed successfully!"
} else {
    Write-Error "Dependency installation failed. Please check the errors above."
    exit 1
}