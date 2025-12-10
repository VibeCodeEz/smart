/*
 * System Monitor Arduino Uno Firmware
 * Optimized for Arduino Uno specifications
 * Hardware: Arduino Uno + 0.96" SSD1306 OLED + 5V Buzzer
 * 
 * WIRING:
 * OLED SSD1306:
 *   VCC → 5V
 *   GND → GND  
 *   SDA → A4
 *   SCL → A5
 * 
 * Buzzer:
 *   (+) → Pin 9
 *   (-) → GND
 */

#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <ArduinoJson.h>

// Display configuration for Arduino Uno
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1
#define SCREEN_ADDRESS 0x3C
#define MAX_LINE_LENGTH 256  // sanity limit for incoming serial lines

// Hardware pins for Arduino Uno
#define BUZZER_PIN 9
#define LED_PIN 13
#define SDA_PIN A4  // Arduino Uno I2C SDA
#define SCL_PIN A5  // Arduino Uno I2C SCL

// Constants
#define MAX_JSON_SIZE 256
#define UPDATE_INTERVAL 200
#define CONN_TIMEOUT 5000

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

// System state
float cpu_usage = 0;
float ram_usage = 0;
int process_count = 0;
bool connected = false;
unsigned long lastUpdate = 0;
unsigned long lastHeartbeat = 0;
int animFrame = 0;

// Buzzer state
bool buzzerActive = false;
unsigned long buzzerStart = 0;
int buzzerPattern = 0;

void setup() {
    Serial.begin(9600);
    pinMode(BUZZER_PIN, OUTPUT);
    pinMode(LED_PIN, OUTPUT);
    
    if (!display.begin(SSD1306_SWITCHCAPVCC, SCREEN_ADDRESS)) {
        while (1) delay(100);
    }
    
    display.clearDisplay();
    showStartup();
    display.display();
    
    // Startup beep
    beep(100, 1);
}

void loop() {
    if (Serial.available()) {
        processData();
    }
    
    checkConnection();
    updateDisplay();
    handleBuzzer();
    
    delay(10);
}

void processData() {
    String json = Serial.readStringUntil('\n');
    json.trim();
    
    if (json.length() < 10 || json.length() > MAX_LINE_LENGTH) return;
    
    StaticJsonDocument<MAX_JSON_SIZE> doc;
    DeserializationError error = deserializeJson(doc, json);
    
    if (error) return;
    
    // Parse system data
    cpu_usage = doc["system"]["cpu_usage"] | 0.0;
    ram_usage = doc["system"]["ram_usage"] | 0.0;
    process_count = doc["system"]["process_count"] | 0;
    
    // Parse buzzer commands
    if (doc["buzzer"]["activate"]) {
        String pattern = doc["buzzer"]["pattern"];
        if (pattern == "warning") buzzerPattern = 1;
        else if (pattern == "critical") buzzerPattern = 2;
        else if (pattern == "process_kill") buzzerPattern = 3;
        else buzzerPattern = 0;
        
        if (buzzerPattern > 0) {
            buzzerActive = true;
            buzzerStart = millis();
        }
    }
    
    connected = true;
    lastHeartbeat = millis();
    lastUpdate = millis();
}

void checkConnection() {
    if (millis() - lastHeartbeat > CONN_TIMEOUT) {
        connected = false;
    }
    digitalWrite(LED_PIN, connected);
}

void updateDisplay() {
    if (millis() - lastUpdate < UPDATE_INTERVAL) return;
    
    lastUpdate = millis();
    animFrame = (animFrame + 1) % 4;
    
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    
    if (connected) {
        // Header
        display.setCursor(0, 0);
        display.print(F("SysMonitor"));
        display.fillCircle(120, 4, 2, SSD1306_WHITE);
        
        // CPU bar
        display.setCursor(0, 12);
        display.print(F("CPU:"));
        display.print(cpu_usage, 1);
        display.print(F("%"));
        drawBar(60, 12, cpu_usage);
        
        // RAM bar
        display.setCursor(0, 24);
        display.print(F("RAM:"));
        display.print(ram_usage, 1);
        display.print(F("%"));
        drawBar(60, 24, ram_usage);
        
        // Process count
        display.setCursor(0, 36);
        display.print(F("Proc: "));
        display.print(process_count);
        
        // Status
        display.setCursor(0, 48);
        if (cpu_usage > 90 || ram_usage > 95) {
            display.print(F("CRITICAL"));
        } else if (cpu_usage > 75 || ram_usage > 80) {
            display.print(F("WARNING"));
        } else {
            display.print(F("NORMAL"));
        }
        
        // Animation dots
        display.setCursor(100, 56);
        for (int i = 0; i < animFrame; i++) {
            display.print(F("."));
        }
    } else {
        // Disconnected screen
        display.setCursor(24, 10);
        display.print(F("Waiting for PC"));
        display.setCursor(10, 28);
        display.print(F("Reconnect cable"));
        
        display.setCursor(40, 48);
        for (int i = 0; i <= animFrame; i++) {
            display.print(F("."));
        }
    }
    
    display.display();
}

void drawBar(int x, int y, float value) {
    int width = 60;
    int height = 8;
    
    // Border
    display.drawRect(x, y, width, height, SSD1306_WHITE);
    
    // Fill
    int fillWidth = (value / 100.0) * (width - 2);
    if (fillWidth > 0) {
        display.fillRect(x + 1, y + 1, fillWidth, height - 2, SSD1306_WHITE);
    }
}

void showStartup() {
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(20, 25);
    display.print(F("System Monitor"));
    display.setCursor(40, 40);
    display.print(F("Ready"));
}

void handleBuzzer() {
    if (!buzzerActive) return;
    
    unsigned long elapsed = millis() - buzzerStart;
    
    switch (buzzerPattern) {
        case 1: // Warning
            if (elapsed < 1000 && elapsed % 300 < 100) {
                digitalWrite(BUZZER_PIN, HIGH);
            } else {
                digitalWrite(BUZZER_PIN, LOW);
            }
            if (elapsed > 1000) buzzerActive = false;
            break;
            
        case 2: // Critical
            if (elapsed < 2000 && elapsed % 150 < 75) {
                digitalWrite(BUZZER_PIN, HIGH);
            } else {
                digitalWrite(BUZZER_PIN, LOW);
            }
            if (elapsed > 2000) buzzerActive = false;
            break;
            
        case 3: // Process kill
            if (elapsed < 500) {
                digitalWrite(BUZZER_PIN, HIGH);
            } else {
                digitalWrite(BUZZER_PIN, LOW);
                buzzerActive = false;
            }
            break;
            
        default:
            buzzerActive = false;
            break;
    }
    
    if (!buzzerActive) {
        digitalWrite(BUZZER_PIN, LOW);
    }
}

void beep(int duration, int count) {
    for (int i = 0; i < count; i++) {
        digitalWrite(BUZZER_PIN, HIGH);
        delay(duration);
        digitalWrite(BUZZER_PIN, LOW);
        if (i < count - 1) delay(duration / 2);
    }
}
