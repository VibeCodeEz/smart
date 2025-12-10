#!/usr/bin/env powershell
<#
.SYNOPSIS
    Arduino Build and Deploy Script for System Monitor
    Compatible with RovoDev workflow and Arduino CLI

.DESCRIPTION
    This script automates the complete Arduino development workflow:
    - Installs Arduino CLI if needed
    - Installs required libraries
    - Compiles the Arduino sketch
    - Uploads firmware to Arduino Micro
    - Provides testing and monitoring capabilities

.PARAMETER Port
    Serial port for Arduino (auto-detected if not specified)

.PARAMETER BoardFQBN
    Fully Qualified Board Name (default: arduino:avr:micro)

.PARAMETER SketchPath
    Path to Arduino sketch directory (default: ./arduino/SystemMonitor)

.PARAMETER InstallLibraries
    Force reinstall of Arduino libraries

.PARAMETER TestOnly
    Only test compilation without uploading

.PARAMETER MonitorSerial
    Open serial monitor after upload

.EXAMPLE
    .\arduino_build_deploy.ps1
    Auto-detect port and upload firmware

.EXAMPLE
    .\arduino_build_deploy.ps1 -Port COM5 -MonitorSerial
    Upload to COM5 and open serial monitor

.EXAMPLE
    .\arduino_build_deploy.ps1 -TestOnly
    Test compilation only
#>

[CmdletBinding()]
param(
    [string]$Port = "AUTO",
    [string]$BoardFQBN = "arduino:avr:uno",
    [string]$SketchPath = ".\arduino\SystemMonitor",
    [switch]$InstallLibraries = $false,
    [switch]$TestOnly = $false,
    [switch]$MonitorSerial = $false,
    [switch]$Verbose = $false
)

# Script configuration
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

# Paths and URLs
$ArduinoCLIUrl = "https://downloads.arduino.cc/arduino-cli/arduino-cli_latest_Windows_64bit.zip"
$ArduinoCLIPath = "$env:LOCALAPPDATA\Arduino15\arduino-cli.exe"
$ArduinoCLIDir = Split-Path $ArduinoCLIPath
$TempDir = [System.IO.Path]::GetTempPath()

# Required libraries with versions
$RequiredLibraries = @(
    @{Name="Adafruit SSD1306"; Version="2.5.7"},
    @{Name="Adafruit GFX Library"; Version="1.11.9"},
    @{Name="ArduinoJson"; Version="6.21.5"}
)

# Color output functions
function Write-ColorOutput {
    param([string]$Message, [string]$Color = "White")
    
    $colors = @{
        "Red" = [ConsoleColor]::Red
        "Green" = [ConsoleColor]::Green
        "Yellow" = [ConsoleColor]::Yellow
        "Blue" = [ConsoleColor]::Blue
        "Cyan" = [ConsoleColor]::Cyan
        "Magenta" = [ConsoleColor]::Magenta
        "White" = [ConsoleColor]::White
    }
    
    Write-Host $Message -ForegroundColor $colors[$Color]
}

function Write-Success { param([string]$Message) Write-ColorOutput "✅ $Message" "Green" }
function Write-Error { param([string]$Message) Write-ColorOutput "❌ $Message" "Red" }
function Write-Warning { param([string]$Message) Write-ColorOutput "⚠️  $Message" "Yellow" }
function Write-Info { param([string]$Message) Write-ColorOutput "ℹ️  $Message" "Blue" }
function Write-Progress { param([string]$Message) Write-ColorOutput "🔄 $Message" "Cyan" }

function Test-ArduinoCLI {
    """Test if Arduino CLI is available and working"""
    try {
        $version = & $ArduinoCLIPath version 2>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Success "Arduino CLI found: $version"
            return $true
        }
    }
    catch {
        # Arduino CLI not found or not working
    }
    
    return $false
}

function Install-ArduinoCLI {
    """Download and install Arduino CLI"""
    Write-Progress "Installing Arduino CLI..."
    
    try {
        # Create directory if it doesn't exist
        if (!(Test-Path $ArduinoCLIDir)) {
            New-Item -ItemType Directory -Path $ArduinoCLIDir -Force | Out-Null
        }
        
        # Download Arduino CLI
        $zipPath = Join-Path $TempDir "arduino-cli.zip"
        Write-Info "Downloading Arduino CLI from $ArduinoCLIUrl"
        
        Invoke-WebRequest -Uri $ArduinoCLIUrl -OutFile $zipPath -UseBasicParsing
        
        # Extract Arduino CLI
        Write-Info "Extracting Arduino CLI to $ArduinoCLIDir"
        Expand-Archive -Path $zipPath -DestinationPath $ArduinoCLIDir -Force
        
        # Clean up
        Remove-Item $zipPath -Force
        
        # Verify installation
        if (Test-ArduinoCLI) {
            Write-Success "Arduino CLI installed successfully"
            return $true
        } else {
            throw "Arduino CLI installation verification failed"
        }
    }
    catch {
        Write-Error "Failed to install Arduino CLI: $_"
        return $false
    }
}

function Initialize-ArduinoCLI {
    """Initialize Arduino CLI configuration"""
    Write-Progress "Initializing Arduino CLI configuration..."
    
    try {
        # Update package index
        Write-Info "Updating Arduino package index..."
        & $ArduinoCLIPath core update-index
        if ($LASTEXITCODE -ne 0) { throw "Failed to update package index" }
        
        # Install Arduino AVR core
        Write-Info "Installing Arduino AVR core..."
        & $ArduinoCLIPath core install arduino:avr
        if ($LASTEXITCODE -ne 0) { throw "Failed to install Arduino AVR core" }
        
        Write-Success "Arduino CLI initialized successfully"
        return $true
    }
    catch {
        Write-Error "Failed to initialize Arduino CLI: $_"
        return $false
    }
}

function Install-ArduinoLibraries {
    """Install required Arduino libraries"""
    Write-Progress "Installing required Arduino libraries..."
    
    foreach ($library in $RequiredLibraries) {
        try {
            $libName = $library.Name
            $libVersion = $library.Version
            
            Write-Info "Installing $libName@$libVersion..."
            & $ArduinoCLIPath lib install "$libName@$libVersion"
            
            if ($LASTEXITCODE -eq 0) {
                Write-Success "$libName installed successfully"
            } else {
                Write-Warning "Failed to install $libName, trying without version..."
                & $ArduinoCLIPath lib install "$libName"
                if ($LASTEXITCODE -eq 0) {
                    Write-Success "$libName installed (latest version)"
                } else {
                    throw "Failed to install $libName"
                }
            }
        }
        catch {
            Write-Error "Library installation failed: $_"
            return $false
        }
    }
    
    Write-Success "All required libraries installed"
    return $true
}

function Get-ArduinoPort {
    """Auto-detect Arduino port or validate specified port"""
    param([string]$SpecifiedPort = "AUTO")
    
    if ($SpecifiedPort -ne "AUTO") {
        Write-Info "Using specified port: $SpecifiedPort"
        return $SpecifiedPort
    }
    
    Write-Progress "Auto-detecting Arduino port..."
    
    try {
        $boards = & $ArduinoCLIPath board list --format json | ConvertFrom-Json
        
        # Look for Arduino boards
        $arduinoPorts = $boards.detected_ports | Where-Object {
            $_.boards -and ($_.boards.name -like "*Arduino*" -or $_.boards.name -like "*Micro*")
        }
        
        if ($arduinoPorts) {
            $detectedPort = $arduinoPorts[0].port.address
            Write-Success "Arduino detected on port: $detectedPort"
            return $detectedPort
        }
        
        # Fallback: look for any USB serial device
        $usbPorts = $boards.detected_ports | Where-Object {
            $_.port.protocol -eq "serial" -and $_.port.address -like "COM*"
        }
        
        if ($usbPorts) {
            $fallbackPort = $usbPorts[0].port.address
            Write-Warning "No Arduino detected, using USB port: $fallbackPort"
            return $fallbackPort
        }
        
        throw "No suitable serial ports found"
    }
    catch {
        Write-Error "Port detection failed: $_"
        Write-Info "Available ports:"
        & $ArduinoCLIPath board list
        return $null
    }
}

function Test-ArduinoSketch {
    """Test compilation of Arduino sketch"""
    param([string]$SketchPath, [string]$BoardFQBN)
    
    Write-Progress "Testing sketch compilation..."
    
    try {
        $sketchFile = Get-ChildItem -Path $SketchPath -Filter "*.ino" | Select-Object -First 1
        if (!$sketchFile) {
            throw "No .ino file found in $SketchPath"
        }
        
        Write-Info "Compiling sketch: $($sketchFile.Name)"
        & $ArduinoCLIPath compile --fqbn $BoardFQBN $SketchPath --verbose
        
        if ($LASTEXITCODE -eq 0) {
            Write-Success "Sketch compiled successfully"
            return $true
        } else {
            throw "Compilation failed with exit code $LASTEXITCODE"
        }
    }
    catch {
        Write-Error "Sketch compilation failed: $_"
        return $false
    }
}

function Upload-ArduinoSketch {
    """Upload compiled sketch to Arduino"""
    param([string]$SketchPath, [string]$BoardFQBN, [string]$Port)
    
    Write-Progress "Uploading sketch to Arduino..."
    
    try {
        Write-Info "Uploading to $Port using $BoardFQBN..."
        & $ArduinoCLIPath upload -p $Port --fqbn $BoardFQBN $SketchPath --verbose
        
        if ($LASTEXITCODE -eq 0) {
            Write-Success "Sketch uploaded successfully"
            return $true
        } else {
            throw "Upload failed with exit code $LASTEXITCODE"
        }
    }
    catch {
        Write-Error "Sketch upload failed: $_"
        return $false
    }
}

function Start-SerialMonitor {
    """Start serial monitor for Arduino"""
    param([string]$Port, [int]$BaudRate = 9600)
    
    Write-Info "Starting serial monitor on $Port at $BaudRate baud..."
    Write-Info "Press Ctrl+C to stop monitoring"
    
    try {
        & $ArduinoCLIPath monitor -p $Port --config baudrate=$BaudRate
    }
    catch {
        Write-Warning "Serial monitor stopped or failed: $_"
    }
}

function Test-SketchDirectory {
    """Validate sketch directory structure"""
    param([string]$SketchPath)
    
    if (!(Test-Path $SketchPath)) {
        Write-Error "Sketch directory not found: $SketchPath"
        return $false
    }
    
    $inoFiles = Get-ChildItem -Path $SketchPath -Filter "*.ino"
    if ($inoFiles.Count -eq 0) {
        Write-Error "No .ino files found in $SketchPath"
        return $false
    }
    
    Write-Success "Sketch directory validated: $SketchPath"
    return $true
}

function Show-Summary {
    """Show deployment summary"""
    param([string]$SketchPath, [string]$Port, [string]$BoardFQBN, [bool]$Success)
    
    Write-ColorOutput "`n" + "="*60 "Cyan"
    Write-ColorOutput "ARDUINO DEPLOYMENT SUMMARY" "Cyan"
    Write-ColorOutput "="*60 "Cyan"
    Write-ColorOutput "Sketch Path: $SketchPath" "White"
    Write-ColorOutput "Target Board: $BoardFQBN" "White"
    Write-ColorOutput "Upload Port: $Port" "White"
    Write-ColorOutput "Status: $(if($Success){'SUCCESS'}else{'FAILED'})" $(if($Success){'Green'}else{'Red'})
    Write-ColorOutput "="*60 "Cyan"
    
    if ($Success) {
        Write-ColorOutput "`nArduino is ready for system monitoring!" "Green"
        Write-ColorOutput "You can now run the Python application to start monitoring." "White"
    } else {
        Write-ColorOutput "`nDeployment failed. Check the errors above." "Red"
        Write-ColorOutput "Common solutions:" "Yellow"
        Write-ColorOutput "- Ensure Arduino is connected and drivers are installed" "White"
        Write-ColorOutput "- Try a different USB port or cable" "White"
        Write-ColorOutput "- Check if another application is using the serial port" "White"
    }
}

# Main execution
function Main {
    Write-ColorOutput "Arduino System Monitor - Build & Deploy Script" "Cyan"
    Write-ColorOutput "Compatible with RovoDev workflow" "White"
    Write-ColorOutput ""
    
    # Validate sketch directory
    if (!(Test-SketchDirectory $SketchPath)) {
        exit 1
    }
    
    # Install Arduino CLI if needed
    if (!(Test-ArduinoCLI)) {
        if (!(Install-ArduinoCLI)) {
            Write-Error "Arduino CLI installation failed"
            exit 1
        }
        
        if (!(Initialize-ArduinoCLI)) {
            Write-Error "Arduino CLI initialization failed"
            exit 1
        }
    }
    
    # Install libraries if requested or if they're missing
    if ($InstallLibraries -or $true) {  # Always check libraries
        if (!(Install-ArduinoLibraries)) {
            Write-Error "Library installation failed"
            exit 1
        }
    }
    
    # Test compilation
    if (!(Test-ArduinoSketch $SketchPath $BoardFQBN)) {
        Show-Summary $SketchPath "N/A" $BoardFQBN $false
        exit 1
    }
    
    # If test-only mode, stop here
    if ($TestOnly) {
        Write-Success "Test compilation completed successfully"
        exit 0
    }
    
    # Detect Arduino port
    $detectedPort = Get-ArduinoPort $Port
    if (!$detectedPort) {
        Write-Error "Could not detect Arduino port"
        exit 1
    }
    
    # Upload sketch
    $uploadSuccess = Upload-ArduinoSketch $SketchPath $BoardFQBN $detectedPort
    
    # Show summary
    Show-Summary $SketchPath $detectedPort $BoardFQBN $uploadSuccess
    
    # Start serial monitor if requested and upload was successful
    if ($MonitorSerial -and $uploadSuccess) {
        Write-Info "`nStarting serial monitor..."
        Start-Sleep -Seconds 2  # Give Arduino time to restart
        Start-SerialMonitor $detectedPort
    }
    
    # Exit with appropriate code
    if ($uploadSuccess) {
        exit 0
    } else {
        exit 1
    }
}

# Execute main function
try {
    Main
}
catch {
    Write-Error "Unexpected error: $_"
    exit 1
}