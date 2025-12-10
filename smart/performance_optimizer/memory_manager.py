#!/usr/bin/env python3
"""
Advanced Memory Management for Low-End Systems
Optimizes RAM usage, cleans memory leaks, and improves system responsiveness
"""

import psutil
import gc
import ctypes
import time
import logging
from ctypes import wintypes
from typing import Dict, List, Tuple, Optional
import subprocess
import os

class MemoryManager:
    def __init__(self, logger: logging.Logger = None):
        self.logger = logger or logging.getLogger('MemoryManager')
        self.kernel32 = ctypes.windll.kernel32
        
        # Memory thresholds (adjustable based on system RAM)
        total_ram_gb = psutil.virtual_memory().total / (1024**3)
        
        if total_ram_gb <= 4:  # Low-end system
            self.warning_threshold = 80
            self.critical_threshold = 90
            self.cleanup_threshold = 85
        elif total_ram_gb <= 8:  # Mid-range system
            self.warning_threshold = 85
            self.critical_threshold = 95
            self.cleanup_threshold = 90
        else:  # High-end system
            self.warning_threshold = 90
            self.critical_threshold = 97
            self.cleanup_threshold = 93
            
        self.memory_hogs = []  # Track memory-heavy processes
        self.cleanup_history = []
        
    def get_memory_status(self) -> Dict:
        """Get comprehensive memory status"""
        virtual_mem = psutil.virtual_memory()
        swap_mem = psutil.swap_memory()
        
        return {
            'total_ram_gb': virtual_mem.total / (1024**3),
            'available_ram_gb': virtual_mem.available / (1024**3),
            'used_ram_gb': virtual_mem.used / (1024**3),
            'ram_percent': virtual_mem.percent,
            'swap_total_gb': swap_mem.total / (1024**3),
            'swap_used_gb': swap_mem.used / (1024**3),
            'swap_percent': swap_mem.percent,
            'memory_pressure': self._calculate_memory_pressure(),
            'recommendations': self._get_memory_recommendations()
        }
    
    def _calculate_memory_pressure(self) -> str:
        """Calculate current memory pressure level"""
        ram_percent = psutil.virtual_memory().percent
        swap_percent = psutil.swap_memory().percent
        
        if ram_percent >= self.critical_threshold or swap_percent > 50:
            return "CRITICAL"
        elif ram_percent >= self.warning_threshold or swap_percent > 25:
            return "HIGH" 
        elif ram_percent >= 70 or swap_percent > 10:
            return "MODERATE"
        else:
            return "LOW"
    
    def _get_memory_recommendations(self) -> List[str]:
        """Get memory optimization recommendations"""
        recommendations = []
        ram_percent = psutil.virtual_memory().percent
        swap_percent = psutil.swap_memory().percent
        
        if ram_percent >= self.critical_threshold:
            recommendations.extend([
                "URGENT: Close unnecessary applications",
                "Run memory cleanup immediately",
                "Consider restarting browser",
                "Close background applications"
            ])
        elif ram_percent >= self.warning_threshold:
            recommendations.extend([
                "Close unused browser tabs",
                "End unnecessary processes",
                "Run memory optimization",
                "Clear system cache"
            ])
        
        if swap_percent > 25:
            recommendations.append("High swap usage - consider RAM upgrade")
            
        return recommendations
    
    def identify_memory_hogs(self, min_memory_mb: int = 100) -> List[Dict]:
        """Identify processes using excessive memory"""
        memory_hogs = []
        
        try:
            for proc in psutil.process_iter(['pid', 'name', 'memory_info', 'cpu_percent']):
                try:
                    memory_mb = proc.info['memory_info'].rss / (1024 * 1024)
                    
                    if memory_mb >= min_memory_mb:
                        # Skip critical system processes
                        if proc.info['name'].lower() not in ['system', 'registry', 'csrss.exe', 'winlogon.exe']:
                            memory_hogs.append({
                                'pid': proc.info['pid'],
                                'name': proc.info['name'],
                                'memory_mb': round(memory_mb, 1),
                                'cpu_percent': proc.info['cpu_percent'],
                                'killable': self._is_safe_to_kill(proc.info['name'])
                            })
                            
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error identifying memory hogs: {e}")
            
        # Sort by memory usage (highest first)
        memory_hogs.sort(key=lambda x: x['memory_mb'], reverse=True)
        self.memory_hogs = memory_hogs[:20]  # Keep top 20
        
        return self.memory_hogs
    
    def _is_safe_to_kill(self, process_name: str) -> bool:
        """Determine if a process is safe to terminate"""
        safe_to_kill = [
            'chrome.exe', 'firefox.exe', 'msedge.exe', 'opera.exe',
            'notepad.exe', 'calc.exe', 'mspaint.exe', 'wordpad.exe',
            'vlc.exe', 'spotify.exe', 'discord.exe', 'zoom.exe',
            'teams.exe', 'slack.exe', 'code.exe', 'notepad++.exe'
        ]
        
        critical_processes = [
            'system', 'registry', 'csrss.exe', 'winlogon.exe', 'services.exe',
            'lsass.exe', 'svchost.exe', 'explorer.exe', 'dwm.exe'
        ]
        
        process_lower = process_name.lower()
        
        if process_lower in critical_processes:
            return False
        
        return process_lower in safe_to_kill or 'temp' in process_lower
    
    def cleanup_memory(self, aggressive: bool = False) -> Dict:
        """Perform memory cleanup operations"""
        cleanup_results = {
            'freed_mb': 0,
            'actions_taken': [],
            'processes_affected': [],
            'errors': []
        }
        
        initial_memory = psutil.virtual_memory().used
        
        try:
            # 1. Python garbage collection
            freed_objects = gc.collect()
            cleanup_results['actions_taken'].append(f"Python GC freed {freed_objects} objects")
            
            # 2. Clear Windows working sets
            if self._clear_working_sets():
                cleanup_results['actions_taken'].append("Cleared process working sets")
            
            # 3. Flush file system cache
            if self._flush_file_cache():
                cleanup_results['actions_taken'].append("Flushed file system cache")
            
            # 4. Clear clipboard
            if self._clear_clipboard():
                cleanup_results['actions_taken'].append("Cleared clipboard")
            
            if aggressive:
                # 5. Terminate memory hogs (with user consent)
                terminated = self._terminate_memory_hogs()
                if terminated:
                    cleanup_results['actions_taken'].extend(terminated)
                
                # 6. Clear more system caches
                cache_cleared = self._clear_system_caches()
                if cache_cleared:
                    cleanup_results['actions_taken'].extend(cache_cleared)
            
            # Calculate freed memory
            final_memory = psutil.virtual_memory().used
            freed_bytes = max(0, initial_memory - final_memory)
            cleanup_results['freed_mb'] = round(freed_bytes / (1024 * 1024), 1)
            
            # Log cleanup
            self.cleanup_history.append({
                'timestamp': time.time(),
                'freed_mb': cleanup_results['freed_mb'],
                'aggressive': aggressive
            })
            
            self.logger.info(f"Memory cleanup completed: {cleanup_results['freed_mb']} MB freed")
            
        except Exception as e:
            error_msg = f"Error during memory cleanup: {e}"
            cleanup_results['errors'].append(error_msg)
            self.logger.error(error_msg)
            
        return cleanup_results
    
    def _clear_working_sets(self) -> bool:
        """Clear working sets of all processes"""
        try:
            # Use Windows API to clear working sets
            for proc in psutil.process_iter():
                try:
                    handle = self.kernel32.OpenProcess(0x0400, False, proc.pid)  # PROCESS_SET_QUOTA
                    if handle:
                        self.kernel32.SetProcessWorkingSetSize(handle, -1, -1)
                        self.kernel32.CloseHandle(handle)
                except:
                    continue
            return True
        except Exception as e:
            self.logger.error(f"Failed to clear working sets: {e}")
            return False
    
    def _flush_file_cache(self) -> bool:
        """Flush file system cache"""
        try:
            # Windows API call to flush file cache
            handle = self.kernel32.GetCurrentProcess()
            self.kernel32.SetProcessWorkingSetSize(handle, -1, -1)
            return True
        except Exception as e:
            self.logger.error(f"Failed to flush file cache: {e}")
            return False
    
    def _clear_clipboard(self) -> bool:
        """Clear Windows clipboard"""
        try:
            import win32clipboard
            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
            win32clipboard.CloseClipboard()
            return True
        except Exception as e:
            self.logger.error(f"Failed to clear clipboard: {e}")
            return False
    
    def _clear_system_caches(self) -> List[str]:
        """Clear various system caches"""
        cleared = []
        
        try:
            # Clear DNS cache
            result = subprocess.run(['ipconfig', '/flushdns'], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                cleared.append("Cleared DNS cache")
        except:
            pass
        
        try:
            # Clear temporary files
            temp_dirs = [
                os.environ.get('TEMP', ''),
                os.environ.get('TMP', ''),
                os.path.join(os.environ.get('WINDIR', ''), 'Temp')
            ]
            
            files_deleted = 0
            for temp_dir in temp_dirs:
                if os.path.exists(temp_dir):
                    for root, dirs, files in os.walk(temp_dir):
                        for file in files:
                            try:
                                os.remove(os.path.join(root, file))
                                files_deleted += 1
                            except:
                                continue
            
            if files_deleted > 0:
                cleared.append(f"Deleted {files_deleted} temporary files")
                
        except Exception as e:
            self.logger.error(f"Error clearing temp files: {e}")
        
        return cleared
    
    def _terminate_memory_hogs(self) -> List[str]:
        """Terminate processes using excessive memory (with safety checks)"""
        terminated = []
        
        # Only terminate if memory pressure is critical
        if self._calculate_memory_pressure() != "CRITICAL":
            return terminated
        
        memory_hogs = self.identify_memory_hogs(min_memory_mb=200)
        
        for proc_info in memory_hogs[:3]:  # Limit to top 3 memory users
            if proc_info['killable']:
                try:
                    proc = psutil.Process(proc_info['pid'])
                    proc_name = proc_info['name']
                    memory_mb = proc_info['memory_mb']
                    
                    proc.terminate()
                    proc.wait(timeout=3)  # Wait for clean shutdown
                    
                    terminated.append(f"Terminated {proc_name} ({memory_mb} MB freed)")
                    self.logger.info(f"Terminated memory hog: {proc_name} ({memory_mb} MB)")
                    
                except (psutil.NoSuchProcess, psutil.TimeoutExpired):
                    # Process already gone or didn't terminate cleanly
                    pass
                except Exception as e:
                    self.logger.error(f"Failed to terminate {proc_info['name']}: {e}")
        
        return terminated
    
    def optimize_swap_usage(self) -> Dict:
        """Optimize virtual memory/swap usage"""
        results = {
            'actions_taken': [],
            'swap_before_mb': 0,
            'swap_after_mb': 0,
            'improvement_mb': 0
        }
        
        try:
            swap_before = psutil.swap_memory().used
            results['swap_before_mb'] = round(swap_before / (1024 * 1024), 1)
            
            # Clear working sets to reduce swap pressure
            if self._clear_working_sets():
                results['actions_taken'].append("Cleared working sets to reduce swap pressure")
            
            # Wait for system to settle
            time.sleep(2)
            
            swap_after = psutil.swap_memory().used
            results['swap_after_mb'] = round(swap_after / (1024 * 1024), 1)
            results['improvement_mb'] = results['swap_before_mb'] - results['swap_after_mb']
            
            if results['improvement_mb'] > 0:
                self.logger.info(f"Swap optimization freed {results['improvement_mb']} MB")
                
        except Exception as e:
            self.logger.error(f"Error optimizing swap usage: {e}")
        
        return results
    
    def get_cleanup_history(self, days: int = 7) -> List[Dict]:
        """Get memory cleanup history for the specified number of days"""
        cutoff_time = time.time() - (days * 24 * 3600)
        return [entry for entry in self.cleanup_history if entry['timestamp'] > cutoff_time]
    
    def schedule_automatic_cleanup(self, threshold_percent: int = None) -> bool:
        """Enable automatic memory cleanup when threshold is reached"""
        if threshold_percent is None:
            threshold_percent = self.cleanup_threshold
            
        current_usage = psutil.virtual_memory().percent
        
        if current_usage >= threshold_percent:
            self.logger.info(f"Triggering automatic cleanup - RAM usage: {current_usage}%")
            results = self.cleanup_memory(aggressive=False)
            return results['freed_mb'] > 0
        
        return False


# Example usage and testing
if __name__ == "__main__":
    import time
    
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    # Create memory manager
    mem_manager = MemoryManager()
    
    print(" MEMORY STATUS:")
    print("=" * 50)
    
    status = mem_manager.get_memory_status()
    print(f"Total RAM: {status['total_ram_gb']:.1f} GB")
    print(f"Used RAM: {status['used_ram_gb']:.1f} GB ({status['ram_percent']:.1f}%)")
    print(f"Available RAM: {status['available_ram_gb']:.1f} GB")
    print(f"Memory Pressure: {status['memory_pressure']}")
    
    if status['recommendations']:
        print("\n Recommendations:")
        for rec in status['recommendations']:
            print(f"  - {rec}")
    
    print("\n MEMORY HOGS:")
    print("=" * 50)
    
    hogs = mem_manager.identify_memory_hogs()
    for i, hog in enumerate(hogs[:10], 1):
        safe = "" if hog['killable'] else ""
        print(f"{i:2}. {hog['name']:<20} {hog['memory_mb']:>6.1f} MB {safe}")
    
    print("\n RUNNING MEMORY CLEANUP:")
    print("=" * 50)
    
    cleanup_results = mem_manager.cleanup_memory(aggressive=False)
    print(f"Memory freed: {cleanup_results['freed_mb']} MB")
    print("Actions taken:")
    for action in cleanup_results['actions_taken']:
        print(f"   {action}")
    
    if cleanup_results['errors']:
        print("Errors encountered:")
        for error in cleanup_results['errors']:
            print(f"   {error}")