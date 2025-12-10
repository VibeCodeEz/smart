#!/usr/bin/env python3
"""
Process Optimizer with System Monitoring + Auto Port Detection + OLED Log Output
"""

import psutil
import json
import time
import serial
import serial.tools.list_ports
import os


# -----------------------------------------------------------
# AUTO-DETECT ARDUINO PORT
# -----------------------------------------------------------
def find_arduino_port():
    """Automatically detect Arduino COM port."""
    ports = list(serial.tools.list_ports.comports())
    
    for p in ports:
        # Common Arduino identifiers
        if ("Arduino" in p.description or
            "CH340" in p.description or
            "USB-SERIAL" in p.description or
            "USB Serial" in p.description or
            "Silicon Labs" in p.description):
            
            print(f"✅ Arduino detected on: {p.device}")
            return p.device

    print("⚠ No Arduino found. Defaulting to COM4.")
    return "COM4"


# -----------------------------------------------------------
# MAIN CLASS
# -----------------------------------------------------------
class ProcessOptimizer:
    def __init__(self, serial_port='COM4', baudrate=9600):
        self.serial_port = serial_port
        self.baudrate = baudrate
        self.ser = None
        
    def connect_arduino(self):
        """Connect to Arduino serial port"""
        try:
            self.ser = serial.Serial(self.serial_port, self.baudrate, timeout=1)
            time.sleep(2)  # allow Arduino reset
            print(f"🔌 Connected to Arduino on {self.serial_port}")
            return True
        except serial.SerialException as e:
            print(f"❌ Error connecting to Arduino: {e}")
            return False
    
    def get_system_usage(self):
        """Get current CPU and RAM usage"""
        cpu_usage = psutil.cpu_percent(interval=1)
        ram_usage = psutil.virtual_memory().percent
        return cpu_usage, ram_usage
    
    def generate_json_data(self, cpu_usage, ram_usage):
        """Generate JSON data including display log for OLED"""
        log_message = f"CPU {cpu_usage:.1f}% | RAM {ram_usage:.1f}%"
        
        data = {
            "cpu_usage": round(cpu_usage, 1),
            "ram_usage": round(ram_usage, 1),
            "timestamp": int(time.time()),
            "log": log_message  # OLED text
        }
        return json.dumps(data)
    
    def save_to_json_file(self, data, filename="system_stats.json"):
        """Save data to JSON file"""
        with open(filename, 'w') as f:
            json.dump(json.loads(data), f, indent=2)
        print(f"💾 Data saved to {filename}")
    
    def run(self):
        """Main monitoring loop"""
        if not self.connect_arduino():
            return
        
        print("📡 Starting system monitoring...")
        print("Press Ctrl + C to stop.\n")
        
        try:
            while True:
                cpu_usage, ram_usage = self.get_system_usage()
                json_data = self.generate_json_data(cpu_usage, ram_usage)
                
                self.save_to_json_file(json_data)
                
                if self.ser and self.ser.is_open:
                    self.ser.write((json_data + '\n').encode())
                    print(f"📤 Sent → {json_data}")
                
                time.sleep(2)
                
        except KeyboardInterrupt:
            print("\n🛑 Stopping monitoring...")
        finally:
            if self.ser and self.ser.is_open:
                self.ser.close()
            print("🔒 Serial connection closed.")


# -----------------------------------------------------------
# RUN PROGRAM
# -----------------------------------------------------------
if __name__ == "__main__":
    auto_port = find_arduino_port()
    optimizer = ProcessOptimizer(serial_port=auto_port)
    optimizer.run()
