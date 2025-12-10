#!/usr/bin/env python3


import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import psutil
import logging
import sys
import os
import ctypes
from typing import Dict, Any

# Add local modules to path
sys.path.append(os.path.dirname(__file__))

from core.hardware_controller import HardwareController, SystemData, AlertData
from gui.hardware_panel import HardwarePanel
from performance_optimizer.process_manager import ProcessManager
from performance_optimizer.log_manager import AutoLogManager, LogConfig

class SystemOptimizer:
    def __init__(self):
        self.logger = self._setup_logger()
        
        # Initialize automatic log management
        self._setup_log_management()
        
        # Initialize hardware controller
        self.hardware_controller = HardwareController(logger=self.logger)

        # Optimization utilities
        self.process_manager = ProcessManager(logger=self.logger)
        
        # System monitoring state
        self.monitoring_active = False
        self.monitoring_thread = None
        self.stop_monitoring = threading.Event()
        
        # Alert thresholds
        self.cpu_warning_threshold = 75.0
        self.cpu_critical_threshold = 90.0
        self.ram_warning_threshold = 80.0
        self.ram_critical_threshold = 95.0
        
        # Statistics
        self.optimization_count = 0
        self.alerts_triggered = 0
        self.optimization_running = threading.Event()
        self._one_click_optimizer = None
        self.is_admin = self._check_admin()
        
        # Create GUI
        self._create_gui()
        self._update_admin_badge()
        
    def _setup_logger(self):
        """Setup application logger"""
        # Create logs directory
        os.makedirs('logs', exist_ok=True)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('logs/system_optimizer.log'),
                logging.StreamHandler()
            ]
        )
        return logging.getLogger('SystemOptimizer')
    
    def _setup_log_management(self):
        """Setup automatic log management"""
        try:
            # Configure automatic log management
            log_config = LogConfig(
                max_file_size_mb=5.0,       # 5MB per log file
                max_total_size_mb=50.0,     # 50MB total log storage
                max_age_days=30,            # Keep logs for 30 days
                backup_count=5,             # Keep 5 backup files
                compress_backups=True,      # Compress old logs
                check_interval_minutes=60,  # Check every hour
                auto_cleanup=True           # Enable automatic cleanup
            )
            
            # Initialize log manager
            self.log_manager = AutoLogManager(
                log_directory="logs", 
                config=log_config,
                logger=self.logger
            )

            self.logger.info("Automatic log management enabled")
        
        except Exception as e:
            self.logger.error(f"Failed to setup log management: {e}")
            self.log_manager = None

    def _check_admin(self) -> bool:
        """Check if running with admin rights on Windows"""
        try:
            if os.name == "nt":
                return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            return False
        return False
    
    def _create_gui(self):
        """Create the main GUI application"""
        self.root = tk.Tk()
        self.root.title("System Optimizer with Arduino Monitor")
        self.root.geometry("800x900")
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Create tabs
        self._create_monitoring_tab()
        self._create_performance_tab()
        self._create_hardware_tab()
        self._create_settings_tab()
        
        # Status bar
        self._create_status_bar()
        
        # Menu bar
        self._create_menu_bar()
        
        self.logger.info("GUI initialized successfully")
    
    def _create_monitoring_tab(self):
        """Create system monitoring tab"""
        monitor_frame = ttk.Frame(self.notebook)
        self.notebook.add(monitor_frame, text="System Monitor")
        
        # Control section
        control_frame = tk.LabelFrame(monitor_frame, text="Monitoring Controls", padx=10, pady=10)
        control_frame.pack(fill='x', padx=10, pady=10)
        
        self.monitor_btn = tk.Button(control_frame, text="Start Monitoring", 
                                   command=self._toggle_monitoring,
                                   bg='lightgreen', width=15)
        self.monitor_btn.pack(side='left')
        
        self.auto_optimize = tk.BooleanVar(value=True)
        auto_check = tk.Checkbutton(control_frame, text="Auto Optimization",
                                  variable=self.auto_optimize)
        auto_check.pack(side='left', padx=(20, 0))

        # Admin status and elevation
        self.admin_status_var = tk.StringVar(value="Standard User")
        self.admin_status_label = tk.Label(control_frame, textvariable=self.admin_status_var,
                                          font=('Arial', 9, 'bold'), fg='red')
        self.admin_status_label.pack(side='right', padx=(0, 5))

        self.admin_btn = tk.Button(control_frame, text="Run as Admin",
                                  command=self._relaunch_as_admin, width=12)
        self.admin_btn.pack(side='right', padx=(0, 10))

        self.admin_note = tk.Label(control_frame,
                                   text="Some optimizations require Administrator rights.",
                                   font=('Arial', 8), fg='gray')
        self.admin_note.pack(side='left', padx=(10, 0))
        
        # System stats display
        stats_frame = tk.LabelFrame(monitor_frame, text="System Statistics", padx=10, pady=10)
        stats_frame.pack(fill='both', expand=True, padx=10, pady=10)

        # Primary metrics row with progress bars
        meter_row = tk.Frame(stats_frame)
        meter_row.pack(fill='x', pady=(0, 10))

        # CPU metric card
        cpu_card = tk.Frame(meter_row, bd=1, relief=tk.GROOVE, padx=10, pady=8, bg="#f7f7f7")
        cpu_card.pack(side='left', expand=True, fill='x', padx=(0, 8))
        tk.Label(cpu_card, text="CPU Usage", font=('Arial', 11, 'bold'), bg="#f7f7f7").pack(anchor='w')
        self.cpu_var = tk.StringVar(value="0.0%")
        tk.Label(cpu_card, textvariable=self.cpu_var, font=('Arial', 10), bg="#f7f7f7").pack(anchor='w')
        self.cpu_bar_var = tk.DoubleVar(value=0.0)
        self.cpu_bar = ttk.Progressbar(cpu_card, variable=self.cpu_bar_var, maximum=100, length=220)
        self.cpu_bar.pack(fill='x', pady=(4, 0))

        # RAM metric card
        ram_card = tk.Frame(meter_row, bd=1, relief=tk.GROOVE, padx=10, pady=8, bg="#f7f7f7")
        ram_card.pack(side='left', expand=True, fill='x', padx=(8, 0))
        tk.Label(ram_card, text="RAM Usage", font=('Arial', 11, 'bold'), bg="#f7f7f7").pack(anchor='w')
        self.ram_var = tk.StringVar(value="0.0%")
        tk.Label(ram_card, textvariable=self.ram_var, font=('Arial', 10), bg="#f7f7f7").pack(anchor='w')
        self.ram_bar_var = tk.DoubleVar(value=0.0)
        self.ram_bar = ttk.Progressbar(ram_card, variable=self.ram_bar_var, maximum=100, length=220)
        self.ram_bar.pack(fill='x', pady=(4, 0))

        # Secondary stats chips
        chips_frame = tk.Frame(stats_frame)
        chips_frame.pack(fill='x', pady=(0, 6))

        self.proc_var = tk.StringVar(value="Processes: 0")
        self.opt_var = tk.StringVar(value="Optimizations: 0")
        self.alert_var = tk.StringVar(value="Alerts: 0")

        for var_text in (self.proc_var, self.opt_var, self.alert_var):
            chip = tk.Label(chips_frame, textvariable=var_text, bd=1, relief=tk.GROOVE,
                            padx=10, pady=4, font=('Arial', 10), bg="#eef2f5")
            chip.pack(side='left', padx=4, pady=2)

        # Status badge for health indicator
        self.health_var = tk.StringVar(value="Status: Normal")
        self.health_label = tk.Label(stats_frame, textvariable=self.health_var,
                                     font=('Arial', 10, 'bold'), fg="green")
        self.health_label.pack(anchor='w', pady=(6, 0))
    
    def _create_performance_tab(self):
        """Create performance optimization tab"""
        try:
            from gui.performance_dashboard import PerformanceDashboard
            self.performance_dashboard = PerformanceDashboard(self.notebook, self.hardware_controller)
            self.notebook.add(self.performance_dashboard, text=" Performance Boost")
        except ImportError:
            # Fallback if performance dashboard not available
            perf_frame = ttk.Frame(self.notebook)
            self.notebook.add(perf_frame, text=" Performance Boost")
            tk.Label(perf_frame, text="Performance optimization features loading...", 
                    font=('Arial', 12)).pack(expand=True)
    
    def _create_hardware_tab(self):
        """Create hardware monitoring tab"""
        # Create hardware panel
        self.hardware_panel = HardwarePanel(self.notebook, self.hardware_controller)
        self.notebook.add(self.hardware_panel, text=" Arduino Hardware")
        
    def _create_settings_tab(self):
        """Create settings configuration tab"""
        settings_frame = ttk.Frame(self.notebook)
        self.notebook.add(settings_frame, text="Settings")
        
        # Alert thresholds
        thresh_frame = tk.LabelFrame(settings_frame, text="Alert Thresholds", padx=10, pady=10)
        thresh_frame.pack(fill='x', padx=10, pady=10)
        
        # CPU thresholds
        tk.Label(thresh_frame, text="CPU Warning (%):").grid(row=0, column=0, sticky='w', pady=2)
        self.cpu_warn_scale = tk.Scale(thresh_frame, from_=50, to=95, orient='horizontal',
                                     resolution=5, length=200)
        self.cpu_warn_scale.set(self.cpu_warning_threshold)
        self.cpu_warn_scale.grid(row=0, column=1, padx=(10, 0), pady=2)
        
        tk.Label(thresh_frame, text="CPU Critical (%):").grid(row=1, column=0, sticky='w', pady=2)
        self.cpu_crit_scale = tk.Scale(thresh_frame, from_=60, to=100, orient='horizontal',
                                     resolution=5, length=200)
        self.cpu_crit_scale.set(self.cpu_critical_threshold)
        self.cpu_crit_scale.grid(row=1, column=1, padx=(10, 0), pady=2)
        
        # RAM thresholds
        tk.Label(thresh_frame, text="RAM Warning (%):").grid(row=2, column=0, sticky='w', pady=2)
        self.ram_warn_scale = tk.Scale(thresh_frame, from_=50, to=95, orient='horizontal',
                                     resolution=5, length=200)
        self.ram_warn_scale.set(self.ram_warning_threshold)
        self.ram_warn_scale.grid(row=2, column=1, padx=(10, 0), pady=2)
        
        tk.Label(thresh_frame, text="RAM Critical (%):").grid(row=3, column=0, sticky='w', pady=2)
        self.ram_crit_scale = tk.Scale(thresh_frame, from_=60, to=100, orient='horizontal',
                                     resolution=5, length=200)
        self.ram_crit_scale.set(self.ram_critical_threshold)
        self.ram_crit_scale.grid(row=3, column=1, padx=(10, 0), pady=2)
        
        # Apply button
        apply_btn = tk.Button(thresh_frame, text="Apply Settings", command=self._apply_settings)
        apply_btn.grid(row=4, column=0, columnspan=2, pady=10)
    
    def _create_status_bar(self):
        """Create status bar"""
        self.status_frame = tk.Frame(self.root, relief=tk.SUNKEN, bd=1)
        self.status_frame.pack(side='bottom', fill='x')
        
        self.status_var = tk.StringVar(value="Ready")
        status_label = tk.Label(self.status_frame, textvariable=self.status_var, anchor='w')
        status_label.pack(side='left', padx=5)
        
        # Hardware status
        self.hw_status_var = tk.StringVar(value="Hardware: Disconnected")
        hw_status_label = tk.Label(self.status_frame, textvariable=self.hw_status_var, anchor='e')
        hw_status_label.pack(side='right', padx=5)
    
    def _create_menu_bar(self):
        """Create menu bar"""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Exit", command=self._on_closing)
        
        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_command(label="Process Manager", command=self._show_process_manager)
        tools_menu.add_command(label="System Info", command=self._show_system_info)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self._show_about)
    
    def _toggle_monitoring(self):
        """Toggle system monitoring"""
        if self.monitoring_active:
            self._stop_monitoring_thread()
        else:
            self._start_monitoring_thread()
    
    def _start_monitoring_thread(self):
        """Start system monitoring in separate thread"""
        if not self.monitoring_active:
            self.monitoring_active = True
            self.stop_monitoring.clear()
            self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
            self.monitoring_thread.start()
            
            self.monitor_btn.config(text="Stop Monitoring", bg='lightcoral')
            self.status_var.set("Monitoring active")
            self.logger.info("System monitoring started")
    
    def _stop_monitoring_thread(self):
        """Stop system monitoring"""
        self.monitoring_active = False
        self.stop_monitoring.set()
        
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=2)
        
        self.monitor_btn.config(text="Start Monitoring", bg='lightgreen')
        self.status_var.set("Monitoring stopped")
        self.logger.info("System monitoring stopped")
    
    def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.monitoring_active and not self.stop_monitoring.is_set():
            try:
                # Get system stats
                cpu_usage = psutil.cpu_percent(interval=1)
                ram_usage = psutil.virtual_memory().percent
                process_count = len(psutil.pids())
                
                # Update GUI
                self.root.after(0, self._update_stats_display, cpu_usage, ram_usage, process_count)
                
                # Check for alerts
                alerts = self._check_alerts(cpu_usage, ram_usage)
                
                # Send to hardware if connected
                self._send_to_hardware(cpu_usage, ram_usage, process_count, alerts)
                
                # Auto-optimization if enabled
                if self.auto_optimize.get():
                    self._perform_optimization(cpu_usage, ram_usage)
                
                # Wait before next iteration
                if not self.stop_monitoring.wait(1):  # 1 second interval
                    continue
                else:
                    break
                    
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                break
        
        self.monitoring_active = False
    
    def _update_stats_display(self, cpu_usage, ram_usage, process_count):
        """Update statistics display"""
        self.cpu_var.set(f"CPU: {cpu_usage:.1f}%")
        self.ram_var.set(f"RAM: {ram_usage:.1f}%")
        self.proc_var.set(f"Processes: {process_count}")
        self.opt_var.set(f"Optimizations: {self.optimization_count}")
        self.alert_var.set(f"Alerts: {self.alerts_triggered}")
        self.cpu_bar_var.set(cpu_usage)
        self.ram_bar_var.set(ram_usage)

        # Update health badge color/text
        if cpu_usage >= self.cpu_critical_threshold or ram_usage >= self.ram_critical_threshold:
            self.health_var.set("Status: CRITICAL")
            self.health_label.config(fg="red")
        elif cpu_usage >= self.cpu_warning_threshold or ram_usage >= self.ram_warning_threshold:
            self.health_var.set("Status: HIGH")
            self.health_label.config(fg="darkorange")
        else:
            self.health_var.set("Status: Normal")
            self.health_label.config(fg="green")
    
    def _check_alerts(self, cpu_usage, ram_usage):
        """Check for alert conditions"""
        alerts = {
            'cpu_spike': cpu_usage >= self.cpu_warning_threshold,
            'process_killed': False,  # Will be set by optimization
            'system_alert': cpu_usage >= self.cpu_critical_threshold or ram_usage >= self.ram_critical_threshold,
            'alert_level': 0
        }
        
        if alerts['system_alert']:
            alerts['alert_level'] = 3
        elif alerts['cpu_spike']:
            alerts['alert_level'] = 1
            
        if any([alerts['cpu_spike'], alerts['system_alert']]):
            self.alerts_triggered += 1
            
        return alerts
    
    def _send_to_hardware(self, cpu_usage, ram_usage, process_count, alerts):
        """Send data to Arduino hardware"""
        try:
            optimization_status = "active" if self.auto_optimize.get() else "inactive"
            self.hardware_panel.send_system_data(cpu_usage, ram_usage, process_count, 
                                                optimization_status, alerts)
        except Exception as e:
            self.logger.error(f"Error sending to hardware: {e}")
    
    def _perform_optimization(self, cpu_usage, ram_usage):
        """Perform auto-optimization if thresholds exceeded"""
        if cpu_usage < self.cpu_critical_threshold and ram_usage < self.ram_critical_threshold:
            return

        if self.optimization_running.is_set():
            return

        self.optimization_running.set()

        def run_auto_opt():
            try:
                optimizer = self._get_one_click_optimizer()
                if optimizer:
                    results = optimizer.optimize_system_quick()
                    self.optimization_count += results.get("total_actions", 1)
                    self.logger.info(
                        f"Auto-optimization completed (CPU: {cpu_usage:.1f}%, RAM: {ram_usage:.1f}%, "
                        f"actions: {results.get('total_actions', 0)})"
                    )
                else:
                    # Fallback: basic memory cleanup
                    try:
                        from performance_optimizer.memory_manager import MemoryManager

                        mem_mgr = MemoryManager(logger=self.logger)
                        cleanup_results = mem_mgr.cleanup_memory(aggressive=False)
                        self.optimization_count += 1
                        self.logger.info(
                            f"Auto memory cleanup freed {cleanup_results.get('freed_mb', 0)} MB"
                        )
                    except Exception as mem_err:
                        self.logger.error(f"Fallback memory cleanup failed: {mem_err}")
            except Exception as e:
                self.logger.error(f"Auto-optimization failed: {e}")
            finally:
                self.optimization_running.clear()

        threading.Thread(target=run_auto_opt, daemon=True).start()
    
    def _apply_settings(self):
        """Apply threshold settings"""
        self.cpu_warning_threshold = self.cpu_warn_scale.get()
        self.cpu_critical_threshold = self.cpu_crit_scale.get()
        self.ram_warning_threshold = self.ram_warn_scale.get()
        self.ram_critical_threshold = self.ram_crit_scale.get()
        
        self.status_var.set("Settings applied")
        self.logger.info("Alert thresholds updated")

        # Clamp thresholds to sane bounds
        for attr, low, high in [
            ("cpu_warning_threshold", 0, 100),
            ("cpu_critical_threshold", 0, 100),
            ("ram_warning_threshold", 0, 100),
            ("ram_critical_threshold", 0, 100),
        ]:
            value = getattr(self, attr, 0)
            setattr(self, attr, max(low, min(high, value)))

    def _update_admin_badge(self):
        """Update admin status badge and button state"""
        if self.is_admin:
            self.admin_status_var.set("Administrator")
            self.admin_status_label.config(fg="green")
            self.admin_btn.config(state='disabled', text="Admin Active")
        else:
            self.admin_status_var.set("Standard User")
            self.admin_status_label.config(fg="red")
            self.admin_btn.config(state='normal', text="Run as Admin")

    def _relaunch_as_admin(self):
        """Attempt to relaunch the app with admin privileges on Windows"""
        if os.name != "nt":
            messagebox.showinfo("Run as Admin", "Elevation is only available on Windows.")
            return
        if self.is_admin:
            messagebox.showinfo("Run as Admin", "Already running with administrator privileges.")
            return

        try:
            params = f'"{os.path.abspath(__file__)}"'
            result = ctypes.windll.shell32.ShellExecuteW(
                None, "runas", sys.executable, params, None, 1
            )
            if result <= 32:
                messagebox.showwarning("Run as Admin", "Elevation was cancelled or failed.")
            else:
                self.logger.info("Relaunching as administrator...")
                self.root.after(300, self.root.destroy)
        except Exception as e:
            messagebox.showerror("Run as Admin", f"Failed to relaunch as admin: {e}")

    def _get_one_click_optimizer(self):
        """Lazily load the one-click optimizer if available"""
        if self._one_click_optimizer is not None:
            return self._one_click_optimizer

        try:
            from performance_optimizer.one_click_optimizer import OneClickOptimizer

            self._one_click_optimizer = OneClickOptimizer(logger=self.logger)
            return self._one_click_optimizer
        except ImportError as err:
            self.logger.warning(f"OneClickOptimizer not available: {err}")
        except Exception as err:
            self.logger.error(f"Failed to initialize OneClickOptimizer: {err}")

        return None
    
    def _show_process_manager(self):
        """Show process manager (placeholder)"""
        try:
            hogs = self.process_manager.get_resource_hogs()
            if not hogs:
                messagebox.showinfo("Process Manager", "No heavy processes detected right now.")
                return

            lines = []
            for hog in hogs[:8]:
                safe = "Yes" if hog.safe_to_kill else "No"
                lines.append(
                    f"{hog.name} (PID {hog.pid}) - CPU {hog.cpu_percent:.1f}% | "
                    f"RAM {hog.memory_mb:.1f} MB | Safe to end: {safe}"
                )

            messagebox.showinfo("Process Manager", "Top resource users:\n\n" + "\n".join(lines))
        except Exception as exc:
            self.logger.error(f"Process manager error: {exc}")
            messagebox.showerror("Process Manager", f"Unable to load processes: {exc}")
    
    def _show_system_info(self):
        """Show system information"""
        info = f"""System Information:
        
CPU Cores: {psutil.cpu_count()}
RAM Total: {psutil.virtual_memory().total / (1024**3):.1f} GB
Boot Time: {time.ctime(psutil.boot_time())}
Platform: {sys.platform}"""
        
        messagebox.showinfo("System Info", info)
    
    def _show_about(self):
        """Show about dialog"""
        about_text = """System Optimizer with Arduino Monitor v1.0
        
Enhanced system monitoring with real-time Arduino hardware integration.
Features OLED display output and buzzer alerts.
        
Compatible with RovoDev workflow."""
        
        messagebox.showinfo("About", about_text)
    
    def _on_closing(self):
        """Handle application closing"""
        if self.monitoring_active:
            self._stop_monitoring_thread()
        
        # Stop log management
        if hasattr(self, 'log_manager') and self.log_manager:
            self.log_manager.stop_monitoring()
            self.logger.info("Log management stopped")
        
        # Disconnect hardware
        if hasattr(self, 'hardware_controller'):
            self.hardware_controller.disconnect()
        
        self.logger.info("Application closing")
        self.root.destroy()
    
    def run(self):
        """Run the application"""
        self.logger.info("Starting System Optimizer application")
        
        # Handle window close event
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        
        # Start GUI main loop
        self.root.mainloop()


if __name__ == "__main__":
    app = SystemOptimizer()
    app.run()
