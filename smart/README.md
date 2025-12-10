# System Optimizer with Arduino Hardware Integration

A comprehensive Windows-based system optimizer featuring real-time monitoring with Arduino Micro hardware integration, OLED display output, and buzzer alerts. Fully compatible with RovoDev workflow.

## Features

### 🖥️ System Monitoring
- Real-time CPU and RAM usage monitoring
- Process count tracking
- Auto-optimization with configurable thresholds
- Advanced alert system with multiple severity levels

### 🔧 Hardware Integration
- Arduino Micro with 0.96" I2C OLED SSD1306 display
- 5V buzzer for audio alerts
- Auto-detection of Arduino serial port
- Real-time JSON data transmission
- Hardware status monitoring

### 🎛️ GUI Interface
- Modern tkinter-based interface with multiple tabs
- Live OLED display mirror
- Serial port selection and connection management
- Real-time system statistics dashboard
- Configurable alert thresholds

### ⚠️ Alert System
- CPU spike detection
- Process termination alerts
- System critical alerts
- Customizable buzzer patterns for different alert types

## Hardware Requirements

### Arduino Setup
- **Arduino Uno** (or compatible Arduino)
- **0.96" I2C OLED Display (SSD1306)** - 128x64 pixels
- **5V Buzzer** (active or passive)
- **Jumper wires** and **breadboard**

### Wiring Diagram
```
Arduino Uno      →    OLED SSD1306
---------------------------------
5V              →    VCC
GND             →    GND
A4 (SDA)        →    SDA
A5 (SCL)        →    SCL

Arduino Uno      →    Buzzer
--------------------------
Pin 9           →    Buzzer (+)
GND             →    Buzzer (-)
```

## Software Requirements

### Python Environment
- **Python 3.8+** (tested with 3.11)
- **Windows 10/11** (primary target)
- Required packages (see `requirements.txt`)

### Arduino Environment
- **Arduino IDE 2.x** or **arduino-cli**
- Required libraries (auto-installed by deployment script)

## Installation & Setup

### 1. Quick Setup (Automated)
```powershell
# Clone or download the project
# Navigate to project directory

# Install all dependencies
.\scripts\install_dependencies.ps1

# Build and upload Arduino firmware
.\scripts\arduino_build_deploy.ps1

# Run the application
python system_optimizer.py
```

### 2. Manual Setup

#### Python Dependencies
```bash
pip install -r requirements.txt
```

#### Arduino Setup
```powershell
# Install Arduino CLI (if not already installed)
# The build script will handle this automatically

# Install required Arduino libraries
arduino-cli lib install "Adafruit SSD1306@2.5.7"
arduino-cli lib install "Adafruit GFX Library@1.11.9"
arduino-cli lib install "ArduinoJson@6.21.5"

# Compile and upload
arduino-cli compile --fqbn arduino:avr:micro .\arduino\SystemMonitor
arduino-cli upload -p COM5 --fqbn arduino:avr:micro .\arduino\SystemMonitor
```

## Usage

### Starting the Application
```bash
python system_optimizer.py
```

### Using the GUI

#### System Monitor Tab
- Click **"Start Monitoring"** to begin system monitoring
- Enable **"Auto Optimization"** for automatic process management
- View real-time CPU, RAM, and process statistics

#### Arduino Hardware Tab
- **Connection Status**: Shows Arduino connection state
- **Port Selection**: Choose serial port or use auto-detection
- **OLED Mirror**: Live preview of Arduino OLED display
- **Hardware Controls**: Test buzzer patterns and connection

#### Settings Tab
- Configure **CPU/RAM alert thresholds**
- Adjust **monitoring intervals**
- Set **optimization parameters**

### Arduino Display Output
The OLED displays:
```
SysMonitor        ●  ← Connection indicator
CPU:45.2% RAM:67.8%  ← Real-time usage
Processes: 156       ← Active process count
Opt: ACTIVE          ← Optimization status
Status: NORMAL       ← Alert status
```

### Buzzer Alert Patterns
- **Warning**: 3 short beeps for high CPU/RAM usage
- **Critical**: Rapid beeping for critical system state
- **Process Kill**: Single long beep when processes are terminated
- **System Alert**: 5 medium beeps for system alerts

## RovoDev Integration

### PowerShell Workflow
The project includes comprehensive PowerShell scripts for seamless RovoDev integration:

```powershell
# Complete build and deployment pipeline
.\scripts\arduino_build_deploy.ps1 -MonitorSerial

# Dependency management
.\scripts\install_dependencies.ps1 -DevMode

# Development workflow
.\scripts\arduino_build_deploy.ps1 -TestOnly  # Test compilation
.\scripts\arduino_build_deploy.ps1 -Port COM5 # Upload to specific port
```

### Project Structure
```
├── arduino/
│   └── SystemMonitor/
│       ├── SystemMonitor.ino      # Main Arduino firmware
│       └── libraries.txt          # Required library list
├── core/
│   └── hardware_controller.py     # Hardware communication layer
├── gui/
│   └── hardware_panel.py          # Hardware GUI components
├── config/
│   └── hardware_config.json       # Hardware configuration
├── scripts/
│   ├── arduino_build_deploy.ps1   # Arduino build/upload script
│   └── install_dependencies.ps1   # Dependency installation
├── system_optimizer.py            # Main application entry point
├── requirements.txt               # Python dependencies
└── README.md                      # This file
```

## Configuration

### Hardware Settings
Edit `config/hardware_config.json` to customize:
- Arduino detection patterns
- Serial communication parameters
- OLED display settings
- Buzzer alert patterns
- Safety and timeout values

### Alert Thresholds
Default thresholds (configurable via GUI):
- **CPU Warning**: 75%
- **CPU Critical**: 90%
- **RAM Warning**: 80%
- **RAM Critical**: 95%

## Data Protocol

### JSON Communication Format
```json
{
  "system": {
    "cpu_usage": 45.2,
    "ram_usage": 67.8,
    "process_count": 156,
    "auto_optimization_status": "active",
    "timestamp": 1764585909
  },
  "alerts": {
    "cpu_spike": false,
    "process_killed": false,
    "system_alert": false,
    "alert_level": 0
  },
  "display": {
    "line1": "CPU: 45.2% RAM: 67.8%",
    "line2": "Processes: 156",
    "line3": "Auto-Opt: ACTIVE",
    "line4": "Status: NORMAL"
  },
  "buzzer": {
    "activate": false,
    "pattern": "none",
    "duration": 0
  }
}
```

## Troubleshooting

### Common Issues

#### Arduino Not Detected
- Ensure Arduino drivers are installed
- Try different USB port/cable
- Check Device Manager for serial ports
- Run: `arduino-cli board list` to see available ports

#### Serial Communication Fails
- Verify baud rate matches (9600)
- Close other applications using the serial port
- Check Arduino reset after connection
- Enable logging in hardware_config.json

#### OLED Display Not Working
- Verify I2C wiring (SDA/SCL)
- Check I2C address (default: 0x3C)
- Test with Arduino I2C scanner
- Ensure 3.3V power supply

#### Buzzer Not Working
- Check buzzer wiring to Pin 9
- Verify 5V power supply
- Test with manual buzzer command in GUI
- Try both active and passive buzzers

### Debug Mode
Enable verbose logging:
```python
# In system_optimizer.py
logging.getLogger().setLevel(logging.DEBUG)
```

## Development

### Adding New Features
1. Hardware changes: Modify `arduino/SystemMonitor/SystemMonitor.ino`
2. GUI changes: Edit `gui/hardware_panel.py`
3. Communication: Update `core/hardware_controller.py`
4. Configuration: Adjust `config/hardware_config.json`

### Testing
```powershell
# Test Arduino compilation only
.\scripts\arduino_build_deploy.ps1 -TestOnly

# Test with serial monitor
.\scripts\arduino_build_deploy.ps1 -MonitorSerial

# Run Python tests (if available)
python -m pytest tests/
```

## License

This project is designed for educational and personal use. Compatible with RovoDev development workflow.

## Support

For issues related to:
- **Arduino hardware**: Check wiring and library versions
- **Python dependencies**: Verify requirements.txt installation
- **Serial communication**: Test with Arduino Serial Monitor
- **RovoDev integration**: Ensure PowerShell execution policy allows scripts

---

**Created for RovoDev workflow compatibility**  
*Featuring comprehensive Arduino integration with real-time system monitoring*