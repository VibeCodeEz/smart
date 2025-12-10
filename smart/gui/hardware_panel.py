#!/usr/bin/env python3
"""
Hardware Panel GUI Component for Arduino System Monitor
Provides GUI interface for hardware control and monitoring
Compatible with tkinter and RovoDev workflow
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from typing import Dict, Any, Optional, Callable
from dataclasses import dataclass
import queue

# Import the hardware controller
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from core.hardware_controller import HardwareController, ConnectionStatus, SystemData, AlertData

class OLEDMirror(tk.Frame):
    """Widget that mirrors the Arduino OLED display"""
    
    def __init__(self, parent, width=256, height=128, scale=2):
        super().__init__(parent, bg='black')
        
        self.width = width
        self.height = height
        self.scale = scale
        
        # Create canvas for OLED simulation
        self.canvas = tk.Canvas(
            self,
            width=width,
            height=height,
            bg='black',
            highlightthickness=1,
            highlightbackground='gray'
        )
        self.canvas.pack(padx=5, pady=5)
        
        # Current display content
        self.display_lines = ["", "", "", ""]
        self.connection_status = False
        self.animation_frame = 0
        
        # Setup fonts (monospace for authentic look)
        self.font_small = ('Courier', 8)
        self.font_medium = ('Courier', 10)
        
        # Start animation loop
        self.animate()
    
    def update_display(self, lines: list, connected: bool = True):
        """Update the OLED mirror display"""
        self.display_lines = lines[:4]  # Limit to 4 lines
        self.connection_status = connected
        self._render_display()
    
    def _render_display(self):
        """Render the current display state"""
        self.canvas.delete("all")
        
        if not self.connection_status:
            self._render_disconnected()
            return
        
        # Render header with connection indicator
        self.canvas.create_text(10, 10, text="SysMonitor", fill='white', 
                               font=self.font_small, anchor='w')
        
        # Connection indicator (circle)
        color = 'green' if self.connection_status else 'red'
        self.canvas.create_oval(220, 6, 228, 14, fill=color, outline=color)
        
        # Render display lines
        y_positions = [25, 45, 65, 85]
        for i, line in enumerate(self.display_lines[:4]):
            if line and i < len(y_positions):
                self.canvas.create_text(10, y_positions[i], text=line, 
                                       fill='white', font=self.font_small, anchor='w')
        
        # Animation dots
        dots = "." * ((self.animation_frame % 4) + 1)
        self.canvas.create_text(220, 110, text=dots, fill='white', 
                               font=self.font_small, anchor='w')
    
    def _render_disconnected(self):
        """Render disconnected state"""
        self.canvas.create_text(128, 45, text="WAITING", fill='white', 
                               font=self.font_medium, anchor='center')
        self.canvas.create_text(128, 65, text="FOR PC", fill='white', 
                               font=self.font_medium, anchor='center')
        
        # Animated connection dots
        dots = "." * ((self.animation_frame % 4) + 1)
        self.canvas.create_text(128, 90, text=dots, fill='white', 
                               font=self.font_small, anchor='center')
    
    def animate(self):
        """Animation loop for display updates"""
        self.animation_frame += 1
        if self.connection_status or self.animation_frame % 10 == 0:
            self._render_display()
        self.after(200, self.animate)  # Update every 200ms

class HardwarePanel(tk.Frame):
    """Main hardware panel widget"""
    
    def __init__(self, parent, hardware_controller: HardwareController = None):
        super().__init__(parent)
        
        self.hardware_controller = hardware_controller or HardwareController()
        self.update_queue = queue.Queue()
        
        # Setup hardware controller callbacks
        self.hardware_controller.add_status_callback(self._on_status_change)
        self.hardware_controller.add_data_callback(self._on_data_received)
        
        # State variables
        self.auto_reconnect = tk.BooleanVar(value=True)
        self.selected_port = tk.StringVar()
        self.connection_status_text = tk.StringVar(value="Disconnected")
        self.packets_sent = tk.IntVar()
        self.packets_received = tk.IntVar()
        
        # Create GUI components
        self._create_widgets()
        
        # Start update loop
        self._start_update_loop()
        
        # Initial port scan
        self._refresh_ports()
    
    def _create_widgets(self):
        """Create all GUI widgets"""
        # Main container with padding
        main_frame = tk.Frame(self)
        main_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Title
        title_label = tk.Label(main_frame, text="Arduino Hardware Monitor", 
                              font=('Arial', 14, 'bold'))
        title_label.pack(pady=(0, 10))
        
        # Connection section
        self._create_connection_section(main_frame)
        
        # OLED Mirror section
        self._create_oled_section(main_frame)
        
        # Control section
        self._create_control_section(main_frame)
        
        # Statistics section
        self._create_stats_section(main_frame)
    
    def _create_connection_section(self, parent):
        """Create connection control section"""
        conn_frame = tk.LabelFrame(parent, text="Connection", padx=10, pady=10)
        conn_frame.pack(fill='x', pady=(0, 10))
        
        # Port selection
        port_frame = tk.Frame(conn_frame)
        port_frame.pack(fill='x', pady=(0, 5))
        
        tk.Label(port_frame, text="Port:").pack(side='left')
        
        self.port_combo = ttk.Combobox(port_frame, textvariable=self.selected_port, 
                                       state='readonly', width=15)
        self.port_combo.pack(side='left', padx=(5, 0))
        
        refresh_btn = tk.Button(port_frame, text="Refresh", command=self._refresh_ports,
                               width=3, height=1)
        refresh_btn.pack(side='left', padx=(5, 0))
        
        # Connection controls
        control_frame = tk.Frame(conn_frame)
        control_frame.pack(fill='x', pady=(5, 0))
        
        self.connect_btn = tk.Button(control_frame, text="Connect", 
                                    command=self._toggle_connection,
                                    bg='lightgreen', width=12)
        self.connect_btn.pack(side='left')
        
        tk.Label(control_frame, text="Status:").pack(side='left', padx=(20, 5))
        
        self.status_label = tk.Label(control_frame, textvariable=self.connection_status_text,
                                    fg='red', font=('Arial', 10, 'bold'))
        self.status_label.pack(side='left')
        
        # Auto-reconnect checkbox
        auto_reconnect_check = tk.Checkbutton(control_frame, text="Auto-reconnect",
                                             variable=self.auto_reconnect)
        auto_reconnect_check.pack(side='right')
    
    def _create_oled_section(self, parent):
        """Create OLED mirror section"""
        oled_frame = tk.LabelFrame(parent, text="OLED Display Mirror", padx=10, pady=10)
        oled_frame.pack(fill='both', expand=True, pady=(0, 10))
        
        # OLED mirror widget
        self.oled_mirror = OLEDMirror(oled_frame)
        self.oled_mirror.pack()
        
        # Display controls
        control_frame = tk.Frame(oled_frame)
        control_frame.pack(fill='x', pady=(10, 0))
        
        tk.Label(control_frame, text="Refresh Rate:").pack(side='left')
        
        refresh_scale = tk.Scale(control_frame, from_=100, to=2000, 
                                orient='horizontal', length=150,
                                label='ms', resolution=100)
        refresh_scale.set(1000)
        refresh_scale.pack(side='left', padx=(5, 0))
        
        clear_btn = tk.Button(control_frame, text="Clear Display",
                             command=self._clear_display)
        clear_btn.pack(side='right')
    
    def _create_control_section(self, parent):
        """Create hardware control section"""
        control_frame = tk.LabelFrame(parent, text="Hardware Controls", padx=10, pady=10)
        control_frame.pack(fill='x', pady=(0, 10))
        
        # Buzzer test controls
        buzzer_frame = tk.Frame(control_frame)
        buzzer_frame.pack(fill='x')
        
        tk.Label(buzzer_frame, text="Buzzer Test:").pack(side='left')
        
        patterns = ["warning", "critical", "process_kill", "system_alert"]
        for pattern in patterns:
            btn = tk.Button(buzzer_frame, text=pattern.title(), 
                           command=lambda p=pattern: self._test_buzzer(p),
                           width=10)
            btn.pack(side='left', padx=(5, 0))
    
    def _create_stats_section(self, parent):
        """Create statistics section"""
        stats_frame = tk.LabelFrame(parent, text="Statistics", padx=10, pady=10)
        stats_frame.pack(fill='x')
        
        # Packets stats
        packets_frame = tk.Frame(stats_frame)
        packets_frame.pack(fill='x')
        
        tk.Label(packets_frame, text="Packets Sent:").pack(side='left')
        sent_label = tk.Label(packets_frame, textvariable=self.packets_sent,
                             font=('Arial', 10, 'bold'), fg='blue')
        sent_label.pack(side='left', padx=(5, 20))
        
        tk.Label(packets_frame, text="Packets Received:").pack(side='left')
        recv_label = tk.Label(packets_frame, textvariable=self.packets_received,
                             font=('Arial', 10, 'bold'), fg='green')
        recv_label.pack(side='left', padx=(5, 0))
        
        # Reset button
        reset_btn = tk.Button(packets_frame, text="Reset Stats",
                             command=self._reset_stats)
        reset_btn.pack(side='right')
    
    def _refresh_ports(self):
        """Refresh available serial ports"""
        try:
            ports = self.hardware_controller.detect_arduino_ports()
            port_names = [port['port'] for port in ports]
            
            self.port_combo['values'] = port_names
            
            if port_names:
                # Select the best port automatically
                best_port = self.hardware_controller.get_best_arduino_port()
                if best_port in port_names:
                    self.selected_port.set(best_port)
                else:
                    self.selected_port.set(port_names[0])
            else:
                self.selected_port.set("")
                messagebox.showwarning("No Ports", "No Arduino ports detected!")
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to refresh ports: {e}")
    
    def _toggle_connection(self):
        """Toggle connection to Arduino"""
        if self.hardware_controller.connection_status == ConnectionStatus.CONNECTED:
            self._disconnect()
        else:
            self._connect()
    
    def _connect(self):
        """Connect to Arduino"""
        selected_port = self.selected_port.get()
        if not selected_port:
            messagebox.showerror("Error", "Please select a port first!")
            return
        
        # Update UI
        self.connect_btn.config(text="Connecting...", state='disabled')
        
        # Connect in separate thread to avoid blocking GUI
        threading.Thread(target=self._connect_thread, args=(selected_port,), daemon=True).start()
    
    def _connect_thread(self, port):
        """Connect to Arduino in separate thread"""
        success = self.hardware_controller.connect(port)
        
        # Update UI from main thread
        self.after(0, self._connect_complete, success)
    
    def _connect_complete(self, success):
        """Handle connection completion"""
        if success:
            self.connect_btn.config(text="Disconnect", state='normal', bg='lightcoral')
        else:
            self.connect_btn.config(text="Connect", state='normal', bg='lightgreen')
            messagebox.showerror("Connection Failed", "Could not connect to Arduino!")
    
    def _disconnect(self):
        """Disconnect from Arduino"""
        self.hardware_controller.disconnect()
        self.connect_btn.config(text="Connect", bg='lightgreen')
    
    def _test_buzzer(self, pattern):
        """Test Arduino buzzer with specified pattern"""
        if self.hardware_controller.connection_status != ConnectionStatus.CONNECTED:
            messagebox.showwarning("Not Connected", "Please connect to Arduino first!")
            return
        
        success = self.hardware_controller.test_buzzer(pattern)
        if not success:
            messagebox.showerror("Test Failed", "Could not send buzzer test command!")
    
    def _clear_display(self):
        """Clear the OLED mirror display"""
        self.oled_mirror.update_display(["", "", "", ""], False)
    
    def _reset_stats(self):
        """Reset packet statistics"""
        self.hardware_controller.packets_sent = 0
        self.hardware_controller.packets_received = 0
        self._update_stats()
    
    def _on_status_change(self, status: ConnectionStatus, port: str = None, error: str = None):
        """Handle hardware controller status changes"""
        self.update_queue.put(('status', status, port, error))
    
    def _on_data_received(self, data: Dict[str, Any]):
        """Handle data received from hardware controller"""
        self.update_queue.put(('data', data))
    
    def _start_update_loop(self):
        """Start the GUI update loop"""
        self._process_updates()
    
    def _process_updates(self):
        """Process updates from hardware controller"""
        try:
            while True:
                update_type, *args = self.update_queue.get_nowait()
                
                if update_type == 'status':
                    self._handle_status_update(*args)
                elif update_type == 'data':
                    self._handle_data_update(*args)
                    
        except queue.Empty:
            pass
        
        # Update statistics
        self._update_stats()
        
        # Schedule next update
        self.after(100, self._process_updates)
    
    def _handle_status_update(self, status: ConnectionStatus, port: str, error: str):
        """Handle connection status updates"""
        status_text = status.value.title()
        if port:
            status_text += f" ({port})"
        
        self.connection_status_text.set(status_text)
        
        # Update status label color
        color_map = {
            ConnectionStatus.DISCONNECTED: 'red',
            ConnectionStatus.CONNECTING: 'orange',
            ConnectionStatus.CONNECTED: 'green',
            ConnectionStatus.ERROR: 'red'
        }
        self.status_label.config(fg=color_map.get(status, 'black'))
        
        # Update connection button
        if status == ConnectionStatus.CONNECTED:
            self.connect_btn.config(text="Disconnect", bg='lightcoral', state='normal')
        else:
            self.connect_btn.config(text="Connect", bg='lightgreen', state='normal')
        
        # Update OLED mirror connection status
        self.oled_mirror.connection_status = (status == ConnectionStatus.CONNECTED)
        
        if error:
            messagebox.showerror("Connection Error", error)
    
    def _handle_data_update(self, data: Dict[str, Any]):
        """Handle data updates from Arduino"""
        # This can be used to display Arduino responses if needed
        pass
    
    def _update_stats(self):
        """Update packet statistics display"""
        self.packets_sent.set(self.hardware_controller.packets_sent)
        self.packets_received.set(self.hardware_controller.packets_received)
    
    def send_system_data(self, cpu_usage: float, ram_usage: float, process_count: int,
                        optimization_status: str = "active", alerts: dict = None):
        """Send system data to Arduino and update OLED mirror"""
        # Skip send if not connected to avoid noisy errors
        if self.hardware_controller.connection_status != ConnectionStatus.CONNECTED:
            return

        # Create system data object
        system_data = SystemData(
            cpu_usage=cpu_usage,
            ram_usage=ram_usage,
            process_count=process_count,
            auto_optimization_status=optimization_status,
            timestamp=int(time.time())
        )
        
        # Create alert data object
        alerts = alerts or {}
        alert_data = AlertData(
            cpu_spike=alerts.get('cpu_spike', False),
            process_killed=alerts.get('process_killed', False),
            system_alert=alerts.get('system_alert', False),
            alert_level=alerts.get('alert_level', 0)
        )
        
        # Send to hardware controller
        self.hardware_controller.send_system_data(system_data, alert_data)
        
        # Update OLED mirror
        display_lines = [
            f"CPU:{cpu_usage:.1f}% RAM:{ram_usage:.1f}%",
            f"Processes: {process_count}",
            f"Opt: {optimization_status[:8].upper()}",
            "NORMAL" if not any(alerts.values()) else "ALERT"
        ]
        
        self.oled_mirror.update_display(
            display_lines, 
            self.hardware_controller.connection_status == ConnectionStatus.CONNECTED
        )
    
    def get_connection_info(self) -> Dict[str, Any]:
        """Get current hardware connection information"""
        return self.hardware_controller.get_connection_info()


# Test application for standalone hardware panel testing
if __name__ == "__main__":
    import random
    
    def simulate_data():
        """Simulate system data for testing"""
        cpu = random.uniform(10, 95)
        ram = random.uniform(30, 85)
        processes = random.randint(80, 200)
        
        alerts = {
            'cpu_spike': cpu > 80,
            'process_killed': random.random() < 0.1,
            'system_alert': random.random() < 0.05,
            'alert_level': 1 if cpu > 80 or ram > 80 else 0
        }
        
        return cpu, ram, processes, "active", alerts
    
    def update_simulation():
        """Update simulation data"""
        cpu, ram, processes, opt_status, alerts = simulate_data()
        panel.send_system_data(cpu, ram, processes, opt_status, alerts)
        root.after(1000, update_simulation)  # Update every second
    
    # Create test application
    root = tk.Tk()
    root.title("Hardware Panel Test")
    root.geometry("600x700")
    
    # Create hardware panel
    panel = HardwarePanel(root)
    panel.pack(fill='both', expand=True)
    
    # Start simulation
    root.after(2000, update_simulation)  # Start after 2 seconds
    
    root.mainloop()
