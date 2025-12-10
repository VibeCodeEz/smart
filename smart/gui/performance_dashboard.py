#!/usr/bin/env python3
"""
Performance Dashboard GUI for Low-End System Optimization
Integrates one-click optimization with Arduino hardware monitoring
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from typing import Dict, Any, Optional
import sys
import os
import logging

# Add performance modules to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

try:
    from performance_optimizer.one_click_optimizer import OneClickOptimizer
    from performance_optimizer.memory_manager import MemoryManager
    from performance_optimizer.cpu_optimizer import CPUOptimizer
    from performance_optimizer.process_manager import ProcessManager
    from core.hardware_controller import SystemData, AlertData
except ImportError:
    # Fallback if modules not available
    OneClickOptimizer = None
    MemoryManager = None
    CPUOptimizer = None
    ProcessManager = None
    SystemData = None
    AlertData = None

class PerformanceDashboard(tk.Frame):
    def __init__(self, parent, hardware_controller=None):
        super().__init__(parent)
        
        self.logger = logging.getLogger("PerformanceDashboard")
        self.hardware_controller = hardware_controller
        
        # Initialize optimization modules if available
        if OneClickOptimizer:
            self.optimizer = OneClickOptimizer()
            self.optimizer.add_progress_callback(self._on_optimization_progress)
            self.optimizer.add_completion_callback(self._on_optimization_complete)
        else:
            self.optimizer = None

        self.memory_manager = MemoryManager(logger=self.logger) if MemoryManager else None
        self.cpu_optimizer = CPUOptimizer(logger=self.logger) if CPUOptimizer else None
        self.process_manager = ProcessManager(logger=self.logger) if ProcessManager else None
            
        # GUI state variables
        self.optimization_running = threading.Event()
        self.current_operation = tk.StringVar(value="Ready")
        self.progress_var = tk.IntVar(value=0)
        self.performance_score = tk.IntVar(value=0)
        self.memory_usage = tk.DoubleVar(value=0.0)
        self.cpu_usage = tk.DoubleVar(value=0.0)
        self.tools_buttons = []
        
        # Create GUI components
        self._create_widgets()
        
        # Start monitoring thread
        self._start_monitoring()
        
    def _create_widgets(self):
        """Create all dashboard widgets"""
        # Main container
        main_frame = tk.Frame(self)
        main_frame.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Title
        title_label = tk.Label(main_frame, text="System Performance Dashboard", 
                              font=('Arial', 16, 'bold'))
        title_label.pack(pady=(0, 20))
        
        # Performance score section
        self._create_performance_score_section(main_frame)
        
        # System metrics section
        self._create_metrics_section(main_frame)
        
        # One-click optimization section
        self._create_optimization_section(main_frame)
        
        # Advanced tools section
        self._create_advanced_tools_section(main_frame)
        
        # Status section
        self._create_status_section(main_frame)
        
    def _create_performance_score_section(self, parent):
        """Create performance score display"""
        score_frame = tk.LabelFrame(parent, text="System Performance Score", 
                                   padx=15, pady=15)
        score_frame.pack(fill='x', pady=(0, 10))
        
        # Score display
        score_display_frame = tk.Frame(score_frame)
        score_display_frame.pack(fill='x')
        
        # Large score number
        self.score_label = tk.Label(score_display_frame, textvariable=self.performance_score,
                                   font=('Arial', 48, 'bold'), fg='green')
        self.score_label.pack(side='left')
        
        tk.Label(score_display_frame, text="/100", font=('Arial', 24)).pack(side='left')
        
        # Score description
        self.score_desc_label = tk.Label(score_display_frame, text="EXCELLENT",
                                        font=('Arial', 14, 'bold'), fg='green')
        self.score_desc_label.pack(side='right')
        
        # Progress bars for individual metrics
        metrics_frame = tk.Frame(score_frame)
        metrics_frame.pack(fill='x', pady=(10, 0))
        
        # CPU score bar
        tk.Label(metrics_frame, text="CPU Performance:").grid(row=0, column=0, sticky='w')
        self.cpu_score_bar = ttk.Progressbar(metrics_frame, length=200, mode='determinate')
        self.cpu_score_bar.grid(row=0, column=1, padx=(10, 5))
        self.cpu_score_label = tk.Label(metrics_frame, text="0%")
        self.cpu_score_label.grid(row=0, column=2)
        
        # Memory score bar
        tk.Label(metrics_frame, text="Memory Performance:").grid(row=1, column=0, sticky='w')
        self.memory_score_bar = ttk.Progressbar(metrics_frame, length=200, mode='determinate')
        self.memory_score_bar.grid(row=1, column=1, padx=(10, 5), pady=(5, 0))
        self.memory_score_label = tk.Label(metrics_frame, text="0%")
        self.memory_score_label.grid(row=1, column=2, pady=(5, 0))
        
    def _create_metrics_section(self, parent):
        """Create real-time system metrics display"""
        metrics_frame = tk.LabelFrame(parent, text="Real-Time System Metrics", 
                                     padx=15, pady=15)
        metrics_frame.pack(fill='x', pady=(0, 10))
        
        # Metrics grid
        metrics_grid = tk.Frame(metrics_frame)
        metrics_grid.pack(fill='x')
        
        # CPU usage
        tk.Label(metrics_grid, text="CPU Usage:", font=('Arial', 10, 'bold')).grid(row=0, column=0, sticky='w')
        self.cpu_usage_label = tk.Label(metrics_grid, textvariable=self.cpu_usage, 
                                       font=('Arial', 10))
        self.cpu_usage_label.grid(row=0, column=1, sticky='w', padx=(10, 0))
        tk.Label(metrics_grid, text="%").grid(row=0, column=2, sticky='w')
        
        # Memory usage
        tk.Label(metrics_grid, text="Memory Usage:", font=('Arial', 10, 'bold')).grid(row=1, column=0, sticky='w')
        self.memory_usage_label = tk.Label(metrics_grid, textvariable=self.memory_usage,
                                          font=('Arial', 10))
        self.memory_usage_label.grid(row=1, column=1, sticky='w', padx=(10, 0))
        tk.Label(metrics_grid, text="%").grid(row=1, column=2, sticky='w')
        
        # Additional metrics
        self.process_count_var = tk.StringVar(value="0")
        tk.Label(metrics_grid, text="Running Processes:", font=('Arial', 10, 'bold')).grid(row=0, column=3, sticky='w', padx=(20, 0))
        tk.Label(metrics_grid, textvariable=self.process_count_var).grid(row=0, column=4, sticky='w', padx=(10, 0))
        
        self.memory_available_var = tk.StringVar(value="0.0 GB")
        tk.Label(metrics_grid, text="Available Memory:", font=('Arial', 10, 'bold')).grid(row=1, column=3, sticky='w', padx=(20, 0))
        tk.Label(metrics_grid, textvariable=self.memory_available_var).grid(row=1, column=4, sticky='w', padx=(10, 0))
        
    def _create_optimization_section(self, parent):
        """Create one-click optimization section"""
        opt_frame = tk.LabelFrame(parent, text="One-Click Optimization", 
                                 padx=15, pady=15)
        opt_frame.pack(fill='x', pady=(0, 10))
        
        # Optimization buttons
        button_frame = tk.Frame(opt_frame)
        button_frame.pack(fill='x')
        
        # Quick optimize button
        self.quick_opt_btn = tk.Button(button_frame, text="Quick Optimize\n(30 seconds)",
                                      command=self._run_quick_optimization,
                                      bg='lightgreen', font=('Arial', 12, 'bold'),
                                      height=3, width=15)
        self.quick_opt_btn.pack(side='left', padx=(0, 10))
        
        # Deep optimize button
        self.deep_opt_btn = tk.Button(button_frame, text="Deep Optimize\n(2-5 minutes)",
                                     command=self._run_deep_optimization,
                                     bg='lightblue', font=('Arial', 12, 'bold'),
                                     height=3, width=15)
        self.deep_opt_btn.pack(side='left', padx=(0, 10))
        
        # Gaming optimize button
        self.gaming_opt_btn = tk.Button(button_frame, text="Gaming Mode\n(Optimize for games)",
                                       command=self._run_gaming_optimization,
                                       bg='orange', font=('Arial', 12, 'bold'),
                                       height=3, width=15)
        self.gaming_opt_btn.pack(side='left')
        
        # Progress section
        progress_frame = tk.Frame(opt_frame)
        progress_frame.pack(fill='x', pady=(10, 0))
        
        # Current operation label
        tk.Label(progress_frame, text="Status:").pack(side='left')
        self.operation_label = tk.Label(progress_frame, textvariable=self.current_operation,
                                       font=('Arial', 10, 'italic'))
        self.operation_label.pack(side='left', padx=(5, 0))
        
        # Progress bar
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var,
                                           maximum=100, length=300)
        self.progress_bar.pack(side='right')
        
    def _create_advanced_tools_section(self, parent):
        """Create advanced optimization tools"""
        tools_frame = tk.LabelFrame(parent, text="Advanced Tools", 
                                   padx=15, pady=10)
        tools_frame.pack(fill='x', pady=(0, 10))
        
        # Tool buttons in grid
        tools_grid = tk.Frame(tools_frame)
        tools_grid.pack()
        
        # Row 1
        btn_mem = tk.Button(tools_grid, text="Memory Cleanup", command=self._memory_cleanup,
                 width=15)
        btn_mem.grid(row=0, column=0, padx=5, pady=2)
        self.tools_buttons.append(btn_mem)
        btn_proc = tk.Button(tools_grid, text="Process Manager", command=self._show_process_manager,
                 width=15)
        btn_proc.grid(row=0, column=1, padx=5, pady=2)
        self.tools_buttons.append(btn_proc)
        btn_cpu = tk.Button(tools_grid, text="CPU Optimizer", command=self._cpu_optimization,
                 width=15)
        btn_cpu.grid(row=0, column=2, padx=5, pady=2)
        self.tools_buttons.append(btn_cpu)
        
        # Row 2
        btn_disk = tk.Button(tools_grid, text="Disk Cleanup", command=self._disk_cleanup,
                 width=15)
        btn_disk.grid(row=1, column=0, padx=5, pady=2)
        self.tools_buttons.append(btn_disk)
        btn_net = tk.Button(tools_grid, text="Network Boost", command=self._network_optimization,
                 width=15)
        btn_net.grid(row=1, column=1, padx=5, pady=2)
        self.tools_buttons.append(btn_net)
        btn_startup = tk.Button(tools_grid, text="Startup Manager", command=self._startup_manager,
                 width=15)
        btn_startup.grid(row=1, column=2, padx=5, pady=2)
        self.tools_buttons.append(btn_startup)

    def _set_tools_buttons_state(self, state: str):
        """Enable or disable advanced tool buttons."""
        for btn in self.tools_buttons:
            try:
                btn.config(state=state)
            except Exception:
                continue
        
    def _create_status_section(self, parent):
        """Create status and notifications section"""
        status_frame = tk.LabelFrame(parent, text="System Status & Recommendations", 
                                    padx=15, pady=10)
        status_frame.pack(fill='both', expand=True)
        
        # Recommendations text area
        self.recommendations_text = tk.Text(status_frame, height=6, wrap=tk.WORD,
                                          font=('Arial', 9))
        scrollbar = tk.Scrollbar(status_frame, orient="vertical", command=self.recommendations_text.yview)
        self.recommendations_text.configure(yscrollcommand=scrollbar.set)
        
        self.recommendations_text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Insert initial recommendations
        self.recommendations_text.insert('1.0', "Analyzing system performance...\n")
        
    def _start_monitoring(self):
        """Start background monitoring thread"""
        def monitor_loop():
            while True:
                try:
                    self._update_system_metrics()
                    self._update_performance_score()
                    time.sleep(2)  # Update every 2 seconds
                except Exception as e:
                    print(f"Monitoring error: {e}")
                    time.sleep(5)
        
        monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        monitor_thread.start()
        
    def _update_system_metrics(self):
        """Update real-time system metrics"""
        try:
            import psutil
            
            # Update CPU and memory usage
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory_info = psutil.virtual_memory()
            process_count = len(psutil.pids())
            
            # Update GUI variables
            self.cpu_usage.set(round(cpu_percent, 1))
            self.memory_usage.set(round(memory_info.percent, 1))
            self.process_count_var.set(str(process_count))
            self.memory_available_var.set(f"{memory_info.available / (1024**3):.1f} GB")
            
            # Update color coding based on usage
            if cpu_percent >= 90:
                self.cpu_usage_label.config(fg='red')
            elif cpu_percent >= 75:
                self.cpu_usage_label.config(fg='orange')
            else:
                self.cpu_usage_label.config(fg='green')
                
            if memory_info.percent >= 90:
                self.memory_usage_label.config(fg='red')
            elif memory_info.percent >= 80:
                self.memory_usage_label.config(fg='orange')
            else:
                self.memory_usage_label.config(fg='green')
            
            # Send to Arduino if available
            if self.hardware_controller:
                self._send_to_arduino(cpu_percent, memory_info.percent, process_count)
                
        except Exception as e:
            print(f"Metrics update error: {e}")
            
    def _update_performance_score(self):
        """Update performance score display"""
        try:
            if self.optimizer:
                score_data = self.optimizer.get_system_performance_score()
                
                # Update main score
                self.performance_score.set(int(score_data['overall_score']))
                
                # Update score description and color
                rating = score_data['rating']
                self.score_desc_label.config(text=rating)
                
                if rating == "EXCELLENT":
                    color = 'green'
                elif rating == "GOOD":
                    color = 'darkgreen'
                elif rating == "FAIR":
                    color = 'orange'
                else:
                    color = 'red'
                    
                self.score_label.config(fg=color)
                self.score_desc_label.config(fg=color)
                
                # Update individual score bars
                cpu_score = score_data['cpu_score']
                memory_score = score_data['memory_score']
                
                self.cpu_score_bar['value'] = cpu_score
                self.cpu_score_label.config(text=f"{cpu_score:.0f}%")
                
                self.memory_score_bar['value'] = memory_score
                self.memory_score_label.config(text=f"{memory_score:.0f}%")
                
                # Update recommendations
                self._update_recommendations(score_data['recommendations'])
                
        except Exception as e:
            print(f"Score update error: {e}")
            
    def _update_recommendations(self, recommendations):
        """Update recommendations text area"""
        try:
            self.recommendations_text.delete('1.0', tk.END)
            
            timestamp = time.strftime("%H:%M:%S")
            self.recommendations_text.insert('1.0', f"Last updated: {timestamp}\n\n")
            
            if recommendations:
                self.recommendations_text.insert(tk.END, "Recommendations:\n")
                for i, rec in enumerate(recommendations, 1):
                    self.recommendations_text.insert(tk.END, f"  {i}. {rec}\n")
            else:
                self.recommendations_text.insert(tk.END, " System performance is optimal!\n")
                
        except Exception as e:
            print(f"Recommendations update error: {e}")
            
    def _send_to_arduino(self, cpu_percent, memory_percent, process_count):
        """Send performance data to Arduino"""
        try:
            # Determine alert conditions
            alerts = {
                'cpu_spike': cpu_percent >= 85,
                'system_alert': cpu_percent >= 95 or memory_percent >= 95,
                'process_killed': False,  # Would be set by optimization actions
                'alert_level': 2 if cpu_percent >= 95 or memory_percent >= 95 else 
                              1 if cpu_percent >= 85 or memory_percent >= 85 else 0
            }
            
            # Send to hardware controller
            if hasattr(self.hardware_controller, 'send_system_data') and SystemData and AlertData:
                system_data = SystemData(
                    cpu_usage=cpu_percent,
                    ram_usage=memory_percent,
                    process_count=process_count,
                    auto_optimization_status="optimizing" if self.optimization_running.is_set() else "monitoring",
                    timestamp=int(time.time())
                )

                alert_data = AlertData(
                    cpu_spike=alerts['cpu_spike'],
                    process_killed=alerts['process_killed'],
                    system_alert=alerts['system_alert'],
                    alert_level=alerts['alert_level']
                )

                self.hardware_controller.send_system_data(system_data, alert_data)
                
        except Exception as e:
            print(f"Arduino communication error: {e}")
            
    def _run_quick_optimization(self):
        """Run quick system optimization"""
        if self.optimization_running.is_set():
            messagebox.showwarning("Optimization Running", "An optimization is already in progress!")
            return
            
        if not self.optimizer:
            messagebox.showerror("Error", "Optimization modules not available!")
            return
            
        def optimize():
            try:
                self.optimization_running.set()
                self.after(0, self._disable_optimization_buttons)
                
                results = self.optimizer.optimize_system_quick()
                self.after(0, lambda: self._show_optimization_results("Quick Optimization", results))
                
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Optimization Error", f"Quick optimization failed: {e}"))
            finally:
                self.optimization_running.clear()
                self.after(0, self._enable_optimization_buttons)
                self.after(0, lambda: self.current_operation.set("Ready"))
                self.after(0, lambda: self.progress_var.set(0))
        
        threading.Thread(target=optimize, daemon=True).start()
        
    def _run_deep_optimization(self):
        """Run deep system optimization"""
        # Confirm with user
        response = messagebox.askyesno(
            "Deep Optimization",
            "Deep optimization will take 2-5 minutes and may temporarily slow your system.\n\n"
            "Close important applications before proceeding.\n\n"
            "Continue with deep optimization?"
        )
        
        if not response:
            return
            
        if self.optimization_running.is_set():
            messagebox.showwarning("Optimization Running", "An optimization is already in progress!")
            return
            
        if not self.optimizer:
            messagebox.showerror("Error", "Optimization modules not available!")
            return
            
        def optimize():
            try:
                self.optimization_running.set()
                self.after(0, self._disable_optimization_buttons)
                
                results = self.optimizer.optimize_system_deep()
                self.after(0, lambda: self._show_optimization_results("Deep Optimization", results))
                
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Optimization Error", f"Deep optimization failed: {e}"))
            finally:
                self.optimization_running.clear()
                self.after(0, self._enable_optimization_buttons)
                self.after(0, lambda: self.current_operation.set("Ready"))
                self.after(0, lambda: self.progress_var.set(0))
        
        threading.Thread(target=optimize, daemon=True).start()
        
    def _run_gaming_optimization(self):
        """Run gaming-focused optimization"""
        if not self.optimizer:
            messagebox.showerror("Error", "Optimization modules not available!")
            return

        if self.optimization_running.is_set():
            messagebox.showwarning("Optimization Running", "An optimization is already in progress!")
            return

        def optimize():
            try:
                self.optimization_running.set()
                self.after(0, self._disable_optimization_buttons)
                self.after(0, lambda: self.current_operation.set("Gaming optimization running..."))

                results = self.optimizer.optimize_for_gaming()
                self.after(0, lambda: self._show_optimization_results("Gaming Optimization", results))

            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Optimization Error", f"Gaming optimization failed: {e}"))
            finally:
                self.optimization_running.clear()
                self.after(0, self._enable_optimization_buttons)
                self.after(0, lambda: self.current_operation.set("Ready"))
                self.after(0, lambda: self.progress_var.set(0))

        threading.Thread(target=optimize, daemon=True).start()
        
    def _disable_optimization_buttons(self):
        """Disable optimization buttons during operation"""
        self.quick_opt_btn.config(state='disabled')
        self.deep_opt_btn.config(state='disabled')
        self.gaming_opt_btn.config(state='disabled')
        
    def _enable_optimization_buttons(self):
        """Re-enable optimization buttons"""
        self.quick_opt_btn.config(state='normal')
        self.deep_opt_btn.config(state='normal')
        self.gaming_opt_btn.config(state='normal')
        
    def _on_optimization_progress(self, step: str, progress: int):
        """Handle optimization progress updates"""
        def update():
            self.current_operation.set(step)
            self.progress_var.set(progress)
        self.after(0, update)

    def _on_optimization_complete(self, results: Dict):
        """Handle optimization completion"""
        # This will be called by the optimization completion callback
        pass
        
    def _show_optimization_results(self, title: str, results: Dict):
        """Show optimization results dialog"""
        result_window = tk.Toplevel(self)
        result_window.title(f"{title} Results")
        result_window.geometry("500x400")
        result_window.transient(self)
        result_window.grab_set()
        
        # Results display
        text_widget = tk.Text(result_window, wrap=tk.WORD, padx=10, pady=10)
        scrollbar = tk.Scrollbar(result_window, orient="vertical", command=text_widget.yview)
        text_widget.configure(yscrollcommand=scrollbar.set)
        
        # Format results
        content = f"{title} Completed!\n{'=' * 40}\n\n"
        content += f"Duration: {results['total_duration']} seconds\n"
        content += f"Success: {' Yes' if results['overall_success'] else ' No'}\n"
        content += f"Actions taken: {results['total_actions']}\n"
        content += f"Performance improvement: {results['performance_improvement']}\n\n"
        
        if results.get('modules_run'):
            content += "Modules executed:\n"
            for module_result in results['modules_run']:
                content += f"\n {module_result.module}:\n"
                content += f"   Duration: {module_result.duration_seconds}s\n"
                content += f"   Success: {module_result.success}\n"
                content += f"   Gain: {module_result.performance_gain}\n"
                
                if module_result.actions_taken:
                    content += "   Actions:\n"
                    for action in module_result.actions_taken:
                        content += f"     {action}\n"
                        
                if module_result.errors:
                    content += "   Errors:\n"
                    for error in module_result.errors:
                        content += f"     {error}\n"
        
        text_widget.insert('1.0', content)
        text_widget.config(state='disabled')
        
        text_widget.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Close button
        tk.Button(result_window, text="Close", command=result_window.destroy).pack(pady=10)
        
    # Placeholder methods for advanced tools
    def _memory_cleanup(self):
        if not self.memory_manager:
            messagebox.showerror("Memory Cleanup", "Memory manager module is unavailable.")
            return

        results = self.memory_manager.cleanup_memory(aggressive=True)

        message_lines = [
            f"Memory freed: {results.get('freed_mb', 0)} MB",
        ]

        actions = results.get('actions_taken') or []
        if actions:
            message_lines.append("\nActions:")
            message_lines.extend([f"- {action}" for action in actions])

        errors = results.get('errors') or []
        if errors:
            message_lines.append("\nErrors:")
            message_lines.extend([f"- {error}" for error in errors])

        messagebox.showinfo("Memory Cleanup", "\n".join(message_lines))
        
    def _show_process_manager(self):
        if not self.process_manager:
            messagebox.showerror("Process Manager", "Process manager module is unavailable.")
            return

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
        
    def _cpu_optimization(self):
        if not self.cpu_optimizer:
            messagebox.showerror("CPU Optimizer", "CPU optimizer module is unavailable.")
            return

        results = self.cpu_optimizer.optimize_cpu_performance()

        lines = []
        actions = results.get('actions_taken') or []
        if actions:
            lines.append("Actions:")
            lines.extend([f"- {action}" for action in actions])

        errors = results.get('errors') or []
        if errors:
            lines.append("\nErrors:")
            lines.extend([f"- {err}" for err in errors])

        if not lines:
            lines.append("CPU optimization completed with no reported actions.")

        messagebox.showinfo("CPU Optimizer", "\n".join(lines))
        
    def _disk_cleanup(self):
        if not self.optimizer:
            messagebox.showerror("Disk Cleanup", "Optimization modules not available.")
            return
        self._set_tools_buttons_state('disabled')
        self.current_operation.set("Disk cleanup running...")

        def run_cleanup():
            try:
                disk_result = self.optimizer._run_disk_optimization()
                lines = [f"Duration: {disk_result.duration_seconds} seconds"]

                actions = disk_result.actions_taken or []
                if actions:
                    lines.append("\nActions:")
                    lines.extend([f"- {action}" for action in actions])

                errors = disk_result.errors or []
                if errors:
                    lines.append("\nErrors:")
                    lines.extend([f"- {err}" for err in errors])

                self.after(0, lambda: messagebox.showinfo("Disk Cleanup", "\n".join(lines)))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Disk Cleanup", f"Disk cleanup failed: {e}"))
            finally:
                self.after(0, lambda: self._set_tools_buttons_state('normal'))
                self.after(0, lambda: self.current_operation.set("Ready"))

        threading.Thread(target=run_cleanup, daemon=True).start()
        
    def _network_optimization(self):
        if not self.optimizer:
            messagebox.showerror("Network Boost", "Optimization modules not available.")
            return
        self._set_tools_buttons_state('disabled')
        self.current_operation.set("Network optimization running...")

        def run_network():
            try:
                network_result = self.optimizer._run_network_optimization()
                lines = [f"Duration: {network_result.duration_seconds} seconds"]

                actions = network_result.actions_taken or []
                if actions:
                    lines.append("\nActions:")
                    lines.extend([f"- {action}" for action in actions])

                errors = network_result.errors or []
                if errors:
                    lines.append("\nErrors:")
                    lines.extend([f"- {err}" for err in errors])

                self.after(0, lambda: messagebox.showinfo("Network Boost", "\n".join(lines)))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Network Boost", f"Network optimization failed: {e}"))
            finally:
                self.after(0, lambda: self._set_tools_buttons_state('normal'))
                self.after(0, lambda: self.current_operation.set("Ready"))

        threading.Thread(target=run_network, daemon=True).start()
        
    def _startup_manager(self):
        if not self.process_manager:
            messagebox.showerror("Startup Manager", "Process manager module is unavailable.")
            return

        programs = self.process_manager.get_startup_programs()
        if not programs:
            messagebox.showinfo("Startup Manager", "No startup programs were returned.")
            return

        lines = []
        for prog in programs[:10]:
            name = prog.get('name', 'Unknown')
            command = prog.get('command', '')
            location = prog.get('location', '')
            lines.append(f"{name} | {command} | {location}")

        messagebox.showinfo("Startup Manager", "Startup entries:\n\n" + "\n".join(lines))


# Test application
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Performance Dashboard Test")
    root.geometry("800x700")
    
    dashboard = PerformanceDashboard(root)
    dashboard.pack(fill='both', expand=True)
    
    root.mainloop()
