#!/usr/bin/env python3
"""
CPU Performance Optimizer for Low-End Systems
Optimizes CPU usage, manages processes, and improves system responsiveness
"""

import psutil
import time
import logging
import subprocess
import os
import threading
import ctypes
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum
from collections import defaultdict

class ProcessPriority(Enum):
    IDLE = psutil.IDLE_PRIORITY_CLASS
    BELOW_NORMAL = psutil.BELOW_NORMAL_PRIORITY_CLASS
    NORMAL = psutil.NORMAL_PRIORITY_CLASS
    ABOVE_NORMAL = psutil.ABOVE_NORMAL_PRIORITY_CLASS
    HIGH = psutil.HIGH_PRIORITY_CLASS
    REALTIME = psutil.REALTIME_PRIORITY_CLASS

@dataclass
class CPUOptimizationRule:
    process_name: str
    target_priority: ProcessPriority
    cpu_limit_percent: Optional[int] = None
    description: str = ""

class CPUOptimizer:
    def __init__(self, logger: logging.Logger = None):
        self.logger = logger or logging.getLogger('CPUOptimizer')
        
        # CPU monitoring thresholds
        self.cpu_count = psutil.cpu_count()
        self.cpu_warning_threshold = 80
        self.cpu_critical_threshold = 95
        
        # Optimization rules for common applications
        self.optimization_rules = [
            # Background applications - lower priority
            CPUOptimizationRule("chrome.exe", ProcessPriority.BELOW_NORMAL, 25, "Browser background tabs"),
            CPUOptimizationRule("firefox.exe", ProcessPriority.BELOW_NORMAL, 25, "Firefox background"),
            CPUOptimizationRule("msedge.exe", ProcessPriority.BELOW_NORMAL, 25, "Edge background"),
            CPUOptimizationRule("spotify.exe", ProcessPriority.BELOW_NORMAL, 15, "Music player"),
            CPUOptimizationRule("discord.exe", ProcessPriority.BELOW_NORMAL, 10, "Chat application"),
            CPUOptimizationRule("teams.exe", ProcessPriority.BELOW_NORMAL, 20, "Teams background"),
            
            # System applications - normal priority
            CPUOptimizationRule("explorer.exe", ProcessPriority.NORMAL, None, "Windows Explorer"),
            CPUOptimizationRule("dwm.exe", ProcessPriority.HIGH, None, "Desktop Window Manager"),
            
            # Active applications - higher priority when needed
            CPUOptimizationRule("code.exe", ProcessPriority.ABOVE_NORMAL, None, "VS Code editor"),
            CPUOptimizationRule("devenv.exe", ProcessPriority.ABOVE_NORMAL, None, "Visual Studio"),
            CPUOptimizationRule("photoshop.exe", ProcessPriority.ABOVE_NORMAL, None, "Adobe Photoshop"),
            
            # Gaming applications - high priority
            CPUOptimizationRule("steam.exe", ProcessPriority.HIGH, None, "Steam games"),
            CPUOptimizationRule("game*.exe", ProcessPriority.HIGH, None, "Game processes"),
        ]
        
        self.cpu_history = []
        self.optimization_history = []
        
    def get_cpu_status(self) -> Dict:
        """Get comprehensive CPU status and metrics"""
        # Get per-CPU usage
        cpu_per_core = psutil.cpu_percent(interval=1, percpu=True)
        cpu_overall = psutil.cpu_percent(interval=0.1)
        
        # Get CPU frequency info
        try:
            cpu_freq = psutil.cpu_freq()
            current_freq = cpu_freq.current if cpu_freq else 0
            max_freq = cpu_freq.max if cpu_freq else 0
        except:
            current_freq = max_freq = 0
        
        # Calculate CPU load average
        load_avg = psutil.getloadavg() if hasattr(psutil, 'getloadavg') else [0, 0, 0]
        
        # Get CPU temperature if available
        cpu_temp = self._get_cpu_temperature()
        
        # Analyze CPU bottlenecks
        bottlenecks = self._analyze_cpu_bottlenecks()
        
        status = {
            'cpu_percent_overall': round(cpu_overall, 1),
            'cpu_per_core': [round(core, 1) for core in cpu_per_core],
            'cpu_count_logical': psutil.cpu_count(logical=True),
            'cpu_count_physical': psutil.cpu_count(logical=False),
            'current_freq_mhz': round(current_freq, 0) if current_freq else 0,
            'max_freq_mhz': round(max_freq, 0) if max_freq else 0,
            'load_average': [round(load, 2) for load in load_avg],
            'cpu_temperature_c': cpu_temp,
            'cpu_pressure': self._calculate_cpu_pressure(cpu_overall),
            'bottlenecks': bottlenecks,
            'recommendations': self._get_cpu_recommendations(cpu_overall, bottlenecks)
        }
        
        # Store in history
        self.cpu_history.append({
            'timestamp': time.time(),
            'cpu_percent': cpu_overall,
            'cpu_temp': cpu_temp
        })
        
        # Keep only last 100 entries
        if len(self.cpu_history) > 100:
            self.cpu_history = self.cpu_history[-100:]
            
        return status

    def _admin_warning(self) -> Optional[str]:
        """Return a warning message if running without admin on Windows."""
        try:
            if os.name == "nt":
                if not ctypes.windll.shell32.IsUserAnAdmin():
                    return "Some CPU optimizations require administrator privileges; ran without elevation."
        except Exception:
            pass
        return None
    
    def _get_cpu_temperature(self) -> Optional[float]:
        """Get CPU temperature if available"""
        try:
            # Try to get temperature from sensors
            if hasattr(psutil, "sensors_temperatures"):
                temps = psutil.sensors_temperatures()
                if temps:
                    for name, entries in temps.items():
                        for entry in entries:
                            if 'cpu' in name.lower() or 'core' in entry.label.lower():
                                return round(entry.current, 1)
        except:
            pass
        
        # Alternative method using WMI (Windows)
        try:
            import wmi
            w = wmi.WMI(namespace="root\\wmi")
            temperature_info = w.MSAcpi_ThermalZoneTemperature()[0]
            temp_kelvin = int(temperature_info.CurrentTemperature) / 10.0
            temp_celsius = temp_kelvin - 273.15
            return round(temp_celsius, 1)
        except:
            pass
            
        return None
    
    def _calculate_cpu_pressure(self, cpu_percent: float) -> str:
        """Calculate CPU pressure level"""
        if cpu_percent >= self.cpu_critical_threshold:
            return "CRITICAL"
        elif cpu_percent >= self.cpu_warning_threshold:
            return "HIGH"
        elif cpu_percent >= 60:
            return "MODERATE"
        else:
            return "LOW"
    
    def _analyze_cpu_bottlenecks(self) -> List[str]:
        """Analyze potential CPU bottlenecks"""
        bottlenecks = []
        
        try:
            # Check for high CPU processes
            high_cpu_procs = []
            for proc in psutil.process_iter(['name', 'cpu_percent']):
                try:
                    if proc.info['cpu_percent'] > 20:
                        high_cpu_procs.append(proc.info['name'])
                except:
                    continue
            
            if high_cpu_procs:
                bottlenecks.append(f"High CPU processes: {', '.join(high_cpu_procs[:3])}")
            
            # Check for too many running processes
            process_count = len(psutil.pids())
            if process_count > 150:
                bottlenecks.append(f"High process count: {process_count}")
            
            # Check CPU frequency scaling
            try:
                cpu_freq = psutil.cpu_freq()
                if cpu_freq and cpu_freq.current < cpu_freq.max * 0.8:
                    bottlenecks.append("CPU frequency throttled")
            except:
                pass
                
        except Exception as e:
            self.logger.error(f"Error analyzing CPU bottlenecks: {e}")
        
        return bottlenecks
    
    def _get_cpu_recommendations(self, cpu_percent: float, bottlenecks: List[str]) -> List[str]:
        """Get CPU optimization recommendations"""
        recommendations = []
        
        if cpu_percent >= self.cpu_critical_threshold:
            recommendations.extend([
                "URGENT: Close unnecessary applications",
                "End high CPU processes",
                "Enable CPU optimization",
                "Consider restarting system"
            ])
        elif cpu_percent >= self.cpu_warning_threshold:
            recommendations.extend([
                "Close background applications",
                "Optimize process priorities",
                "Enable power performance mode",
                "Check for malware"
            ])
        elif cpu_percent >= 50:
            recommendations.extend([
                "Run process optimization",
                "Enable CPU boost mode",
                "Check startup programs"
            ])
        
        if "High process count" in str(bottlenecks):
            recommendations.append("Disable unnecessary startup programs")
        
        if "CPU frequency throttled" in str(bottlenecks):
            recommendations.append("Check power settings and cooling")
        
        return recommendations
    
    def identify_cpu_hogs(self, min_cpu_percent: float = 5.0) -> List[Dict]:
        """Identify processes using excessive CPU"""
        cpu_hogs = []
        
        try:
            # Sample CPU usage over a short period
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info']):
                try:
                    cpu_percent = proc.info['cpu_percent']
                    
                    if cpu_percent >= min_cpu_percent:
                        memory_mb = proc.info['memory_info'].rss / (1024 * 1024)
                        
                        cpu_hogs.append({
                            'pid': proc.info['pid'],
                            'name': proc.info['name'],
                            'cpu_percent': round(cpu_percent, 1),
                            'memory_mb': round(memory_mb, 1),
                            'optimization_available': self._can_optimize_process(proc.info['name'])
                        })
                        
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error identifying CPU hogs: {e}")
        
        # Sort by CPU usage
        cpu_hogs.sort(key=lambda x: x['cpu_percent'], reverse=True)
        return cpu_hogs[:15]  # Return top 15
    
    def _can_optimize_process(self, process_name: str) -> bool:
        """Check if a process can be optimized"""
        process_lower = process_name.lower()
        
        # Check against optimization rules
        for rule in self.optimization_rules:
            if rule.process_name.replace('*', '') in process_lower:
                return True
        
        # Generally optimizable applications
        optimizable = [
            'chrome', 'firefox', 'edge', 'opera', 'safari',
            'spotify', 'vlc', 'discord', 'teams', 'zoom',
            'notepad', 'calculator', 'paint', 'wordpad'
        ]
        
        return any(app in process_lower for app in optimizable)
    
    def optimize_process_priorities(self, aggressive: bool = False) -> Dict:
        """Optimize process priorities for better performance"""
        optimization_results = {
            'processes_optimized': 0,
            'actions_taken': [],
            'errors': []
        }
        
        try:
            action_counts = defaultdict(int)

            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    process_name = (proc.info['name'] or '').lower()

                    # Find matching optimization rule
                    optimization_rule = None
                    for rule in self.optimization_rules:
                        rule_name = rule.process_name.lower().replace('*', '')
                        if rule_name and rule_name in process_name:
                            optimization_rule = rule
                            break
                    
                    if optimization_rule:
                        process = psutil.Process(proc.info['pid'])
                        current_priority = process.nice()
                        target_nice = self._priority_to_nice(optimization_rule.target_priority)

                        if target_nice is None:
                            continue

                        if current_priority != target_nice:
                            process.nice(target_nice)
                            optimization_results['processes_optimized'] += 1
                            action_label = f"Set {proc.info['name']} priority to {optimization_rule.target_priority.name}"
                            action_counts[action_label] += 1
                    
                    # Apply CPU limits if specified (aggressive mode only)
                    if aggressive and optimization_rule and optimization_rule.cpu_limit_percent:
                        self._apply_cpu_limit(proc.info['pid'], optimization_rule.cpu_limit_percent)
                        
                except (psutil.NoSuchProcess, psutil.AccessDenied, PermissionError):
                    continue
                except Exception as e:
                    optimization_results['errors'].append(f"Error optimizing {proc.info.get('name', 'process')} (PID {proc.info.get('pid', '?')}): {e}")
            
            # Build aggregated action list for cleaner UX
            for action_label, count in action_counts.items():
                if count > 1:
                    optimization_results['actions_taken'].append(f"{action_label} (applied to {count} processes)")
                else:
                    optimization_results['actions_taken'].append(action_label)
                    
        except Exception as e:
            optimization_results['errors'].append(f"General optimization error: {e}")
        
        # Log results
        self.optimization_history.append({
            'timestamp': time.time(),
            'processes_optimized': optimization_results['processes_optimized'],
            'aggressive': aggressive
        })
        
        self.logger.info(f"Process optimization completed: {optimization_results['processes_optimized']} processes optimized")
        
        return optimization_results
    
    def _priority_to_nice(self, priority: ProcessPriority) -> int:
        """Convert ProcessPriority enum to nice value"""
        try:
            if os.name == "nt":
                windows_map = {
                    ProcessPriority.IDLE: psutil.IDLE_PRIORITY_CLASS,
                    ProcessPriority.BELOW_NORMAL: psutil.BELOW_NORMAL_PRIORITY_CLASS,
                    ProcessPriority.NORMAL: psutil.NORMAL_PRIORITY_CLASS,
                    ProcessPriority.ABOVE_NORMAL: psutil.ABOVE_NORMAL_PRIORITY_CLASS,
                    ProcessPriority.HIGH: psutil.HIGH_PRIORITY_CLASS,
                    ProcessPriority.REALTIME: psutil.REALTIME_PRIORITY_CLASS,
                }
                return windows_map.get(priority)
            else:
                unix_map = {
                    ProcessPriority.IDLE: 19,
                    ProcessPriority.BELOW_NORMAL: 10,
                    ProcessPriority.NORMAL: 0,
                    ProcessPriority.ABOVE_NORMAL: -5,
                    ProcessPriority.HIGH: -10,
                    ProcessPriority.REALTIME: -20
                }
                return unix_map.get(priority, 0)
        except Exception:
            return None
    
    def _apply_cpu_limit(self, pid: int, cpu_limit_percent: int):
        """Apply CPU usage limit to a process (Windows specific)"""
        try:
            # This would require more complex implementation using Windows Job Objects
            # For now, just log the intent
            self.logger.info(f"Would apply {cpu_limit_percent}% CPU limit to PID {pid}")
        except Exception as e:
            self.logger.error(f"Failed to apply CPU limit: {e}")
    
    def optimize_cpu_performance(self) -> Dict:
        """Comprehensive CPU performance optimization"""
        results = {
            'actions_taken': [],
            'performance_gain': 0,
            'errors': []
        }
        
        try:
            admin_warning = self._admin_warning()
            if admin_warning:
                results['errors'].append(admin_warning)

            # 1. Optimize process priorities
            priority_results = self.optimize_process_priorities()
            results['actions_taken'].extend(priority_results['actions_taken'])
            results['errors'].extend(priority_results['errors'])
            
            # 2. Set high performance power plan
            if self._set_high_performance_mode():
                results['actions_taken'].append("Enabled high performance power plan")
            
            # 3. Disable CPU core parking (Windows)
            if self._disable_cpu_parking():
                results['actions_taken'].append("Disabled CPU core parking")
            
            # 4. Optimize Windows scheduler
            if self._optimize_scheduler():
                results['actions_taken'].append("Optimized Windows task scheduler")
            
            # 5. Clear CPU cache and optimize memory allocation
            if self._optimize_cpu_cache():
                results['actions_taken'].append("Optimized CPU cache utilization")
                
        except Exception as e:
            results['errors'].append(f"CPU optimization error: {e}")
        
        return results
    
    def _set_high_performance_mode(self) -> bool:
        """Set Windows to high performance power plan"""
        try:
            result = subprocess.run([
                'powercfg', '/setactive', 'SCHEME_MIN'
            ], capture_output=True, text=True)
            return result.returncode == 0
        except Exception as e:
            self.logger.error(f"Failed to set high performance mode: {e}")
            return False
    
    def _disable_cpu_parking(self) -> bool:
        """Disable CPU core parking for better performance"""
        try:
            # Disable core parking via registry (requires admin)
            result = subprocess.run([
                'reg', 'add', 
                'HKLM\\SYSTEM\\CurrentControlSet\\Control\\Power\\PowerSettings\\54533251-82be-4824-96c1-47b60b740d00\\0cc5b647-c1df-4637-891a-dec35c318583',
                '/v', 'ValueMax', '/t', 'REG_DWORD', '/d', '0', '/f'
            ], capture_output=True, text=True)
            return result.returncode == 0
        except Exception as e:
            self.logger.error(f"Failed to disable CPU parking: {e}")
            return False
    
    def _optimize_scheduler(self) -> bool:
        """Optimize Windows task scheduler for performance"""
        try:
            # Set processor scheduling for programs instead of background services
            result = subprocess.run([
                'reg', 'add',
                'HKLM\\SYSTEM\\CurrentControlSet\\Control\\PriorityControl',
                '/v', 'Win32PrioritySeparation', '/t', 'REG_DWORD', '/d', '38', '/f'
            ], capture_output=True, text=True)
            return result.returncode == 0
        except Exception as e:
            self.logger.error(f"Failed to optimize scheduler: {e}")
            return False
    
    def _optimize_cpu_cache(self) -> bool:
        """Optimize CPU cache utilization"""
        try:
            # Set large system cache
            result = subprocess.run([
                'reg', 'add',
                'HKLM\\SYSTEM\\CurrentControlSet\\Control\\Session Manager\\Memory Management',
                '/v', 'LargeSystemCache', '/t', 'REG_DWORD', '/d', '1', '/f'
            ], capture_output=True, text=True)
            return result.returncode == 0
        except Exception as e:
            self.logger.error(f"Failed to optimize CPU cache: {e}")
            return False
    
    def monitor_cpu_continuously(self, duration_seconds: int = 60) -> Dict:
        """Monitor CPU usage continuously and provide insights"""
        monitoring_results = {
            'duration_seconds': duration_seconds,
            'average_cpu': 0,
            'max_cpu': 0,
            'min_cpu': 100,
            'cpu_spikes': 0,
            'recommendations': []
        }
        
        cpu_readings = []
        spike_count = 0
        
        start_time = time.time()
        
        while time.time() - start_time < duration_seconds:
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_readings.append(cpu_percent)
            
            # Count spikes
            if cpu_percent > self.cpu_warning_threshold:
                spike_count += 1
            
            # Update min/max
            monitoring_results['max_cpu'] = max(monitoring_results['max_cpu'], cpu_percent)
            monitoring_results['min_cpu'] = min(monitoring_results['min_cpu'], cpu_percent)
        
        # Calculate average
        monitoring_results['average_cpu'] = round(sum(cpu_readings) / len(cpu_readings), 1)
        monitoring_results['cpu_spikes'] = spike_count
        
        # Generate recommendations based on monitoring
        if monitoring_results['average_cpu'] > self.cpu_warning_threshold:
            monitoring_results['recommendations'].append("High average CPU usage detected")
        
        if spike_count > duration_seconds * 0.1:  # More than 10% of time in spikes
            monitoring_results['recommendations'].append("Frequent CPU spikes detected")
        
        return monitoring_results


# Example usage and testing
if __name__ == "__main__":
    import time
    
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    # Create CPU optimizer
    cpu_optimizer = CPUOptimizer()
    
    print(" CPU STATUS:")
    print("=" * 50)
    
    status = cpu_optimizer.get_cpu_status()
    print(f"CPU Usage: {status['cpu_percent_overall']}%")
    print(f"CPU Cores: {status['cpu_count_logical']} logical, {status['cpu_count_physical']} physical")
    print(f"CPU Frequency: {status['current_freq_mhz']} MHz")
    
    if status['cpu_temperature_c']:
        print(f"CPU Temperature: {status['cpu_temperature_c']}C")
    
    print(f"CPU Pressure: {status['cpu_pressure']}")
    
    if status['bottlenecks']:
        print("\n Bottlenecks detected:")
        for bottleneck in status['bottlenecks']:
            print(f"  - {bottleneck}")
    
    if status['recommendations']:
        print("\n Recommendations:")
        for rec in status['recommendations']:
            print(f"  - {rec}")
    
    print("\n CPU INTENSIVE PROCESSES:")
    print("=" * 50)
    
    cpu_hogs = cpu_optimizer.identify_cpu_hogs()
    for i, hog in enumerate(cpu_hogs[:10], 1):
        opt_available = "" if hog['optimization_available'] else ""
        print(f"{i:2}. {hog['name']:<20} {hog['cpu_percent']:>5.1f}% CPU {hog['memory_mb']:>6.1f} MB {opt_available}")
    
    print("\n RUNNING CPU OPTIMIZATION:")
    print("=" * 50)
    
    optimization_results = cpu_optimizer.optimize_cpu_performance()
    print("Actions taken:")
    for action in optimization_results['actions_taken']:
        print(f"   {action}")
    
    if optimization_results['errors']:
        print("Errors encountered:")
        for error in optimization_results['errors']:
            print(f"   {error}")
    
    print(f"\n Optimization complete!")
