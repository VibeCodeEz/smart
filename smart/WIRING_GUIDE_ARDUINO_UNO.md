# 🔌 Arduino Uno Wiring Guide for System Monitor

## Complete Wiring Diagram

### 📟 OLED SSD1306 Display (0.96" I2C)
```
OLED SSD1306    →    Arduino Uno
─────────────────────────────────
VCC             →    5V
GND             →    GND
SDA             →    A4 (Pin 18)
SCL             →    A5 (Pin 19)
```

### 🔊 5V Buzzer
```
Buzzer          →    Arduino Uno
─────────────────────────────────
Positive (+)    →    Digital Pin 9
Negative (-)    →    GND
```

### 💡 Status LED (Built-in)
```
Built-in LED    →    Arduino Uno
─────────────────────────────────
LED             →    Pin 13 (Built-in)
```

## Visual Wiring Diagram

```
                    Arduino Uno
                 ┌─────────────────┐
          5V  ←──┤ 5V              │
          GND ←──┤ GND         A5  ├──→ SCL (OLED)
                 │             A4  ├──→ SDA (OLED)
                 │                 │
     Buzzer(+) ←─┤ 9           13  ├──→ Built-in LED
                 │                 │
          GND ←──┤ GND             │
                 └─────────────────┘
                         │
                    USB Cable
                    (to Computer)
```

## Breadboard Layout

```
OLED Display (Top of breadboard)
┌─────────────────┐
│ GND VCC SCL SDA │
└─┬───┬───┬───┬───┘
  │   │   │   │
  │   │   │   └─────── A4 (Arduino)
  │   │   └─────────── A5 (Arduino)  
  │   └─────────────── 5V (Arduino)
  └───────────────── GND (Arduino)

Buzzer (Side of breadboard)
┌─────┐
│  +  │ ──────────── Pin 9 (Arduino)
│  -  │ ──────────── GND (Arduino)
└─────┘
```

## Component Specifications

### OLED Display Requirements
- **Type**: 0.96" I2C SSD1306
- **Resolution**: 128x64 pixels
- **Voltage**: 3.3V - 5V (5V recommended for Arduino Uno)
- **Interface**: I2C (2-wire)
- **I2C Address**: 0x3C (default)

### Buzzer Requirements
- **Type**: Active or Passive 5V buzzer
- **Voltage**: 5V
- **Current**: < 30mA
- **Control**: Digital PWM (Pin 9)

### Power Requirements
- **Arduino Uno**: USB powered (5V)
- **Total Current**: ~150mA
- **OLED**: ~20mA
- **Buzzer**: ~20mA (when active)

## Step-by-Step Wiring Instructions

### Step 1: OLED Display Connection
1. **Power Connections:**
   - Connect OLED **VCC** to Arduino **5V**
   - Connect OLED **GND** to Arduino **GND**

2. **I2C Communication:**
   - Connect OLED **SDA** to Arduino **A4**
   - Connect OLED **SCL** to Arduino **A5**

### Step 2: Buzzer Connection
1. **Connect Buzzer positive (+)** to Arduino **Pin 9**
2. **Connect Buzzer negative (-)** to Arduino **GND**

### Step 3: Power Connection
1. **Connect Arduino Uno** to computer via **USB cable**
2. **Verify power LED** on Arduino lights up

## Troubleshooting

### OLED Display Issues
- **No Display**: Check I2C wiring (A4/A5)
- **Garbled Text**: Verify 5V power connection
- **I2C Address**: Use I2C scanner if display not detected

### Buzzer Issues
- **No Sound**: Check Pin 9 connection
- **Continuous Beep**: Check GND connection
- **Weak Sound**: Ensure 5V power supply

### Arduino Connection Issues
- **Not Detected**: Install Arduino Uno drivers
- **Port Access**: Close Arduino IDE or other serial applications
- **Upload Fails**: Press reset button before upload

## Testing Connections

### Test OLED Display
```cpp
// Simple I2C scanner code
#include <Wire.h>
void setup() {
  Wire.begin();
  Serial.begin(9600);
}
void loop() {
  Wire.beginTransmission(0x3C);
  if (Wire.endTransmission() == 0) {
    Serial.println("OLED found at 0x3C");
  }
  delay(1000);
}
```

### Test Buzzer
```cpp
// Simple buzzer test
void setup() {
  pinMode(9, OUTPUT);
}
void loop() {
  digitalWrite(9, HIGH);
  delay(500);
  digitalWrite(9, LOW);
  delay(500);
}
```

## Final Checklist

- [ ] OLED VCC connected to 5V
- [ ] OLED GND connected to GND  
- [ ] OLED SDA connected to A4
- [ ] OLED SCL connected to A5
- [ ] Buzzer (+) connected to Pin 9
- [ ] Buzzer (-) connected to GND
- [ ] Arduino Uno connected via USB
- [ ] No loose connections
- [ ] Power LED on Arduino is lit
- [ ] Ready for firmware upload

## Firmware Upload Commands

```powershell
# Detect Arduino Uno
$ArduinoCLI = "$env:LOCALAPPDATA\Arduino15\arduino-cli.exe"
& $ArduinoCLI board list

# Compile firmware
& $ArduinoCLI compile --fqbn arduino:avr:uno .\arduino\SystemMonitor

# Upload firmware (replace COMX with your port)
& $ArduinoCLI upload -p COMX --fqbn arduino:avr:uno .\arduino\SystemMonitor
```

Once wired correctly, your Arduino Uno will display real-time system data and provide audio alerts!