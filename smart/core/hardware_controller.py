#!/usr/bin/env python3
"""
Hardware Controller for Arduino System Monitor Integration
Handles serial communication, auto-detection, and hardware management
Compatible with RovoDev workflow
"""

import serial
import serial.tools.list_ports
import json
import time
import threading
import queue
import logging
from typing import Optional, Dict, Any, List, Callable
from dataclasses import dataclass
from enum import Enum

class ConnectionStatus(Enum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"

class AlertLevel(Enum):
    NONE = 0
    WARNING = 1
    CRITICAL = 2
    EMERGENCY = 3

@dataclass
class HardwareConfig:
    baud_rate: int = 9600
    timeout: float = 1.0
    reconnect_delay: float = 2.0
    heartbeat_interval: float = 1.0
    max_retries: int = 3
    auto_detect: bool = True
    preferred_port: str = "AUTO"

@dataclass
class SystemData:
    cpu_usage: float = 0.0
    ram_usage: float = 0.0
    process_count: int = 0
    auto_optimization_status: str = "inactive"
    timestamp: int = 0

@dataclass
class AlertData:
    cpu_spike: bool = False
    process_killed: bool = False
    system_alert: bool = False
    alert_level: int = 0

class HardwareController:
    def __init__(self, config: HardwareConfig = None, logger: logging.Logger = None):
        self.config = config or HardwareConfig()
        self.logger = logger or self._setup_logger()
        
        # Serial connection
        self.serial_connection: Optional[serial.Serial] = None
        self.current_port: Optional[str] = None
        self.connection_status = ConnectionStatus.DISCONNECTED
        self.serial_lock = threading.Lock()
        
        # Threading and communication
        self.send_queue = queue.Queue(maxsize=200)
        self.receive_queue = queue.Queue(maxsize=200)
        self.stop_event = threading.Event()
        self.communication_thread: Optional[threading.Thread] = None
        
        # Callbacks
        self.status_callbacks: List[Callable] = []
        self.data_callbacks: List[Callable] = []
        
        # Statistics
        self.packets_sent = 0
        self.packets_received = 0
        self.connection_errors = 0
        self.last_heartbeat = 0
        
        # Arduino detection patterns
        self.arduino_patterns = [
            "Arduino",
            "Arduino Uno",
            "USB-SERIAL CH340",
            "USB Serial Device",
            "Silicon Labs CP210x",
            "FTDI",
            "CH340",
            "Uno"
        ]

    def _setup_logger(self) -> logging.Logger:
        """Setup default logger if none provided"""
        logger = logging.getLogger('HardwareController')
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger

    def add_status_callback(self, callback: Callable):
        """Add callback for connection status changes"""
        self.status_callbacks.append(callback)

    def add_data_callback(self, callback: Callable):
        """Add callback for received data"""
        self.data_callbacks.append(callback)

    def _notify_status_change(self, status: ConnectionStatus, port: str = None, error: str = None):
        """Notify all status callbacks of connection changes"""
        self.connection_status = status
        for callback in self.status_callbacks:
            try:
                callback(status, port, error)
            except Exception as e:
                self.logger.error(f"Error in status callback: {e}")

    def _notify_data_received(self, data: Dict[str, Any]):
        """Notify all data callbacks of received data"""
        for callback in self.data_callbacks:
            try:
                callback(data)
            except Exception as e:
                self.logger.error(f"Error in data callback: {e}")

    def detect_arduino_ports(self) -> List[Dict[str, str]]:
        """Detect all potential Arduino ports"""
        arduino_ports = []
        
        try:
            ports = list(serial.tools.list_ports.comports())
            
            for port in ports:
                for pattern in self.arduino_patterns:
                    if pattern.lower() in port.description.lower():
                        arduino_ports.append({
                            'port': port.device,
                            'description': port.description,
                            'vid_pid': f"{port.vid:04X}:{port.pid:04X}" if port.vid else "Unknown",
                            'manufacturer': port.manufacturer or "Unknown"
                        })
                        break
            
            self.logger.info(f"Found {len(arduino_ports)} potential Arduino ports")
            return arduino_ports
            
        except Exception as e:
            self.logger.error(f"Error detecting Arduino ports: {e}")
            return []

    def get_best_arduino_port(self) -> Optional[str]:
        """Get the best Arduino port candidate"""
        if self.config.preferred_port != "AUTO":
            return self.config.preferred_port
            
        arduino_ports = self.detect_arduino_ports()
        
        if not arduino_ports:
            return None
            
        # Priority order for Arduino detection
        priority_patterns = ["Arduino", "Micro", "CH340"]
        
        for pattern in priority_patterns:
            for port_info in arduino_ports:
                if pattern.lower() in port_info['description'].lower():
                    return port_info['port']
        
        # Return first available if no priority match
        return arduino_ports[0]['port']

    def connect(self, port: str = None) -> bool:
        """Connect to Arduino on specified or auto-detected port"""
        if self.connection_status == ConnectionStatus.CONNECTED:
            self.logger.warning("Already connected to Arduino")
            return True
            
        target_port = port or self.get_best_arduino_port()
        
        if not target_port:
            self.logger.error("No Arduino port found")
            self._notify_status_change(ConnectionStatus.ERROR, error="No Arduino port detected")
            return False
            
        self.logger.info(f"Attempting to connect to Arduino on {target_port}")
        self._notify_status_change(ConnectionStatus.CONNECTING, target_port)
        
        for attempt in range(1, self.config.max_retries + 1):
            try:
                # Close existing connection
                self.disconnect()
                
                # Create new connection
                self.serial_connection = serial.Serial(
                    port=target_port,
                    baudrate=self.config.baud_rate,
                    timeout=self.config.timeout,
                    write_timeout=self.config.timeout
                )
                
                # Wait for Arduino reset
                time.sleep(self.config.reconnect_delay)
                
                # Test connection with ping
                if self._test_connection():
                    self.current_port = target_port
                    self._notify_status_change(ConnectionStatus.CONNECTED, target_port)
                    
                    # Start communication thread
                    self.stop_event.clear()
                    self.communication_thread = threading.Thread(target=self._communication_loop, daemon=True)
                    self.communication_thread.start()
                    
                    self.logger.info(f"Successfully connected to Arduino on {target_port}")
                    return True
                else:
                    self._close_serial()
                    raise Exception("Connection test failed")
                    
            except Exception as e:
                self.connection_errors += 1
                self.logger.warning(f"Connect attempt {attempt}/{self.config.max_retries} failed: {e}")
                if attempt < self.config.max_retries:
                    time.sleep(self.config.reconnect_delay * attempt)  # simple backoff
                    continue
                self._notify_status_change(ConnectionStatus.ERROR, target_port, str(e))
                return False

    def _test_connection(self) -> bool:
        """Test the Arduino connection"""
        try:
            if not self.serial_connection or not self.serial_connection.is_open:
                return False
                
            # Clear any existing data
            self.serial_connection.reset_input_buffer()
            self.serial_connection.reset_output_buffer()
            
            # Send test data
            test_data = {
                "system": {"cpu_usage": 0, "ram_usage": 0, "process_count": 0, 
                          "auto_optimization_status": "test", "timestamp": int(time.time())},
                "alerts": {"cpu_spike": False, "process_killed": False, 
                          "system_alert": False, "alert_level": 0},
                "display": {"line1": "Connection Test", "line2": "", "line3": "", "line4": ""},
                "buzzer": {"activate": False, "pattern": "none", "duration": 0}
            }
            
            json_data = json.dumps(test_data)
            self.serial_connection.write((json_data + '\n').encode('utf-8'))
            self.serial_connection.flush()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Connection test failed: {e}")
            return False

    def disconnect(self):
        """Disconnect from Arduino"""
        self.logger.info("Disconnecting from Arduino")
        
        # Stop communication thread
        self.stop_event.set()
        if self.communication_thread and self.communication_thread.is_alive():
            self.communication_thread.join(timeout=2)
        
        self._close_serial()
        self._notify_status_change(ConnectionStatus.DISCONNECTED)

    def _close_serial(self):
        """Safely close the serial connection"""
        try:
            with self.serial_lock:
                if self.serial_connection and self.serial_connection.is_open:
                    self.serial_connection.close()
        except Exception as e:
            self.logger.error(f"Error closing serial connection: {e}")
        finally:
            self.serial_connection = None
            self.current_port = None

    def send_system_data(self, system_data: SystemData, alert_data: AlertData = None):
        """Send system monitoring data to Arduino"""
        if self.connection_status != ConnectionStatus.CONNECTED:
            return False
            
        alert_data = alert_data or AlertData()
        
        # Format data for Arduino display
        display_data = self._format_display_data(system_data, alert_data)
        
        # Create JSON packet
        packet = {
            "system": {
                "cpu_usage": round(system_data.cpu_usage, 1),
                "ram_usage": round(system_data.ram_usage, 1),
                "process_count": system_data.process_count,
                "auto_optimization_status": system_data.auto_optimization_status,
                "timestamp": system_data.timestamp or int(time.time())
            },
            "alerts": {
                "cpu_spike": alert_data.cpu_spike,
                "process_killed": alert_data.process_killed,
                "system_alert": alert_data.system_alert,
                "alert_level": alert_data.alert_level
            },
            "display": display_data,
            "buzzer": self._determine_buzzer_action(system_data, alert_data)
        }
        
        # Queue for sending
        try:
            # If queue is full, drop the oldest packet to keep latest data flowing
            if self.send_queue.full():
                try:
                    self.send_queue.get_nowait()
                except queue.Empty:
                    pass
            self.send_queue.put_nowait(packet)
            return True
        except queue.Full:
            self.logger.warning("Send queue full, dropping packet")
            return False

    def _format_display_data(self, system_data: SystemData, alert_data: AlertData) -> Dict[str, str]:
        """Format system data for OLED display"""
        line1 = f"CPU:{system_data.cpu_usage:.1f}% RAM:{system_data.ram_usage:.1f}%"
        line2 = f"Processes: {system_data.process_count}"
        line3 = f"Opt: {system_data.auto_optimization_status[:8].upper()}"
        
        # Status line with alerts
        status_parts = []
        if alert_data.cpu_spike:
            status_parts.append("CPU!")
        if alert_data.process_killed:
            status_parts.append("KILL")
        if alert_data.system_alert:
            status_parts.append("ALERT")
            
        line4 = " ".join(status_parts) if status_parts else "NORMAL"
        
        return {
            "line1": line1[:21],  # Limit to display width
            "line2": line2[:21],
            "line3": line3[:21],
            "line4": line4[:21]
        }

    def _determine_buzzer_action(self, system_data: SystemData, alert_data: AlertData) -> Dict[str, Any]:
        """Determine buzzer action based on system state"""
        if alert_data.system_alert:
            return {"activate": True, "pattern": "system_alert", "duration": 1500}
        elif alert_data.process_killed:
            return {"activate": True, "pattern": "process_kill", "duration": 500}
        elif system_data.cpu_usage >= 90 or system_data.ram_usage >= 95:
            return {"activate": True, "pattern": "critical", "duration": 2000}
        elif system_data.cpu_usage >= 75 or system_data.ram_usage >= 80:
            return {"activate": True, "pattern": "warning", "duration": 1000}
        else:
            return {"activate": False, "pattern": "none", "duration": 0}

    def _communication_loop(self):
        """Main communication thread loop"""
        self.logger.info("Starting communication loop")
        last_heartbeat = time.time()
        
        while not self.stop_event.is_set():
            try:
                # Send queued data
                self._process_send_queue()
                
                # Read incoming data
                self._process_incoming_data()
                
                # Heartbeat check
                current_time = time.time()
                if current_time - last_heartbeat > self.config.heartbeat_interval:
                    if not self._send_heartbeat():
                        self.connection_errors += 1
                        self.logger.warning("Heartbeat failed")
                        break
                    last_heartbeat = current_time
                
                time.sleep(0.01)  # Small delay to prevent CPU spinning
                
            except Exception as e:
                self.logger.error(f"Communication loop error: {e}")
                break
        
        self.logger.info("Communication loop ended")
        self._close_serial()
        if self.connection_status == ConnectionStatus.CONNECTED:
            self._notify_status_change(ConnectionStatus.DISCONNECTED)

    def _process_send_queue(self):
        """Process outgoing data queue"""
        try:
            while not self.send_queue.empty():
                packet = self.send_queue.get_nowait()
                if self._send_packet(packet):
                    self.packets_sent += 1
                else:
                    break
        except queue.Empty:
            pass

    def _send_packet(self, packet: Dict[str, Any]) -> bool:
        """Send a single packet to Arduino"""
        try:
            if not self.serial_connection or not self.serial_connection.is_open:
                return False

            json_data = json.dumps(packet)
            with self.serial_lock:
                self.serial_connection.write((json_data + '\n').encode('utf-8'))
                self.serial_connection.flush()
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to send packet: {e}")
            return False

    def _process_incoming_data(self):
        """Process incoming data from Arduino"""
        try:
            if not self.serial_connection or not self.serial_connection.is_open:
                return

            with self.serial_lock:
                line = ""
                if self.serial_connection.in_waiting > 0:
                    # Limit read length to avoid buffer overflow issues
                    raw = self.serial_connection.readline(size=256)
                    if len(raw) > 256:
                        return
                    line = raw.decode('utf-8', errors='ignore').strip()

            if line:
                self.packets_received += 1
                self._notify_data_received({'raw': line, 'timestamp': time.time()})

        except Exception as e:
            self.logger.error(f"Error processing incoming data: {e}")

    def _send_heartbeat(self) -> bool:
        """Send heartbeat to maintain connection"""
        heartbeat_packet = {
            "system": {"cpu_usage": 0, "ram_usage": 0, "process_count": 0,
                      "auto_optimization_status": "heartbeat", "timestamp": int(time.time())},
            "alerts": {"cpu_spike": False, "process_killed": False,
                      "system_alert": False, "alert_level": 0},
            "display": {"line1": "", "line2": "", "line3": "", "line4": ""},
            "buzzer": {"activate": False, "pattern": "none", "duration": 0}
        }
        
        return self._send_packet(heartbeat_packet)

    def get_connection_info(self) -> Dict[str, Any]:
        """Get current connection information"""
        return {
            'status': self.connection_status.value,
            'port': self.current_port,
            'baud_rate': self.config.baud_rate,
            'packets_sent': self.packets_sent,
            'packets_received': self.packets_received,
            'connection_errors': self.connection_errors,
            'available_ports': self.detect_arduino_ports()
        }

    def test_buzzer(self, pattern: str = "warning") -> bool:
        """Test the Arduino buzzer"""
        if self.connection_status != ConnectionStatus.CONNECTED:
            return False
            
        test_packet = {
            "system": {"cpu_usage": 0, "ram_usage": 0, "process_count": 0,
                      "auto_optimization_status": "test", "timestamp": int(time.time())},
            "alerts": {"cpu_spike": False, "process_killed": False,
                      "system_alert": False, "alert_level": 1},
            "display": {"line1": "Buzzer Test", "line2": "", "line3": "", "line4": ""},
            "buzzer": {"activate": True, "pattern": pattern, "duration": 1000}
        }
        
        return self._send_packet(test_packet)

    def __del__(self):
        """Cleanup when object is destroyed"""
        self.disconnect()
