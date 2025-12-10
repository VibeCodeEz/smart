#!/usr/bin/env python3
"""
Advanced Process Manager for System Optimization
Provides process monitoring, management, and optimization features
"""

import psutil
import time
import logging
import subprocess
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

class ProcessAction(Enum):
    TERMINATE = "terminate"
    SUSPEND = "suspend"
    RESUME = "resume"
    SET_PRIORITY = "set_priority"
    SET_AFFINITY = "set_affinity"

@dataclass
class ProcessInfo:
    pid: int
    name: str
    cpu_percent: float
    memory_mb: float
    status: str
    priority: int
    create_time: float
    cmdline: List[str]
    safe_to_kill: bool

class ProcessManager:
    def __init__(self, logger: logging.Logger = None):
        self.logger = logger or logging.getLogger('ProcessManager')
        
        # Critical system processes that should never be terminated
        self.critical_processes = {
            'system', 'registry', 'csrss.exe', 'winlogon.exe', 'services.exe',
            'lsass.exe', 'svchost.exe', 'explorer.exe', 'dwm.exe', 'wininit.exe',
            'smss.exe', 'conhost.exe', 'fontdrvhost.exe', 'sihost.exe'
        }
        
        # Processes that can be safely managed
        self.manageable_processes = {
            'chrome.exe', 'firefox.exe', 'msedge.exe', 'opera.exe', 'brave.exe',
            'notepad.exe', 'calc.exe', 'mspaint.exe', 'wordpad.exe', 'code.exe',
            'vlc.exe', 'spotify.exe', 'discord.exe', 'zoom.exe', 'teams.exe',
            'slack.exe', 'notepad++.exe', 'steam.exe', 'origin.exe'
        }
        
        self.process_cache = {}
        self.last_scan_time = 0
        
    def get_all_processes(self, refresh: bool = True) -> List[ProcessInfo]:
        """Get information about all running processes"""
        if not refresh and time.time() - self.last_scan_time < 5:
            return list(self.process_cache.values())

        processes = []
        # expire cache if it grows too large
        if len(self.process_cache) > 500:
            self.process_cache.clear()

        try:
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info', 
                                           'status', 'nice', 'create_time', 'cmdline']):
                try:
                    info = proc.info
                    memory_mb = info['memory_info'].rss / (1024 * 1024) if info['memory_info'] else 0
                    
                    process_info = ProcessInfo(
                        pid=info['pid'],
                        name=info['name'] or 'Unknown',
                        cpu_percent=info['cpu_percent'] or 0,
                        memory_mb=round(memory_mb, 1),
                        status=info['status'] or 'unknown',
                        priority=info['nice'] or 0,
                        create_time=info['create_time'] or 0,
                        cmdline=info['cmdline'] or [],
                        safe_to_kill=self._is_safe_to_kill(info['name'])
                    )
                    
                    processes.append(process_info)
                    self.process_cache[info['pid']] = process_info
                    
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
                    
        except Exception as e:
            self.logger.error(f"Error scanning processes: {e}")
        
        self.last_scan_time = time.time()
        return processes
    
    def _is_safe_to_kill(self, process_name: str) -> bool:
        """Determine if a process is safe to terminate"""
        if not process_name:
            return False
            
        name_lower = process_name.lower()
        
        # Never terminate critical system processes
        if name_lower in self.critical_processes:
            return False
        
        # Safe to terminate known applications
        if name_lower in self.manageable_processes:
            return True
        
        # Safe to terminate temporary processes
        if 'temp' in name_lower or 'tmp' in name_lower:
            return True
        
        return False
    
    def get_resource_hogs(self, cpu_threshold: float = 10.0, 
                         memory_threshold: float = 100.0) -> List[ProcessInfo]:
        """Get processes using excessive resources"""
        all_processes = self.get_all_processes()
        
        resource_hogs = []
        for proc in all_processes:
            if (proc.cpu_percent >= cpu_threshold or 
                proc.memory_mb >= memory_threshold):
                if not proc.name.lower() in self.critical_processes:
                    resource_hogs.append(proc)
        
        # Sort by combined resource usage
        resource_hogs.sort(
            key=lambda p: p.cpu_percent + (p.memory_mb / 10), 
            reverse=True
        )
        
        return resource_hogs[:20]  # Top 20 resource users
    
    def terminate_process(self, pid: int, force: bool = False) -> bool:
        """Safely terminate a process"""
        try:
            proc = psutil.Process(pid)
            
            # Double-check if it's safe to terminate
            if not self._is_safe_to_kill(proc.name()) and not force:
                self.logger.warning(f"Refusing to terminate critical process: {proc.name()}")
                return False
            
            # Try graceful termination first
            proc.terminate()
            
            # Wait for process to terminate
            try:
                proc.wait(timeout=5)
                self.logger.info(f"Successfully terminated process: {proc.name()} (PID: {pid})")
                return True
            except psutil.TimeoutExpired:
                if force:
                    # Force kill if graceful termination failed
                    proc.kill()
                    self.logger.info(f"Force killed process: {proc.name()} (PID: {pid})")
                    return True
                else:
                    self.logger.warning(f"Process did not terminate gracefully: {proc.name()}")
                    return False
                    
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            self.logger.error(f"Failed to terminate process {pid}: {e}")
            return False
    
    def suspend_process(self, pid: int) -> bool:
        """Suspend a process"""
        try:
            proc = psutil.Process(pid)
            proc.suspend()
            self.logger.info(f"Suspended process: {proc.name()} (PID: {pid})")
            return True
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            self.logger.error(f"Failed to suspend process {pid}: {e}")
            return False
    
    def resume_process(self, pid: int) -> bool:
        """Resume a suspended process"""
        try:
            proc = psutil.Process(pid)
            proc.resume()
            self.logger.info(f"Resumed process: {proc.name()} (PID: {pid})")
            return True
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            self.logger.error(f"Failed to resume process {pid}: {e}")
            return False
    
    def set_process_priority(self, pid: int, priority_class: int) -> bool:
        """Set process priority"""
        try:
            proc = psutil.Process(pid)
            proc.nice(priority_class)
            self.logger.info(f"Set priority for {proc.name()} (PID: {pid}) to {priority_class}")
            return True
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            self.logger.error(f"Failed to set priority for process {pid}: {e}")
            return False
    
    def get_process_tree(self, pid: int) -> Dict:
        """Get process tree starting from given PID"""
        try:
            root_proc = psutil.Process(pid)
            tree = {
                'pid': pid,
                'name': root_proc.name(),
                'children': []
            }
            
            for child in root_proc.children(recursive=True):
                try:
                    tree['children'].append({
                        'pid': child.pid,
                        'name': child.name(),
                        'status': child.status()
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            return tree
            
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            self.logger.error(f"Failed to get process tree for {pid}: {e}")
            return {}
    
    def cleanup_zombie_processes(self) -> int:
        """Clean up zombie processes"""
        cleaned = 0
        
        for proc in psutil.process_iter(['pid', 'status']):
            try:
                if proc.info['status'] == psutil.STATUS_ZOMBIE:
                    proc.terminate()
                    cleaned += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        if cleaned > 0:
            self.logger.info(f"Cleaned up {cleaned} zombie processes")
        
        return cleaned
    
    def get_startup_programs(self) -> List[Dict]:
        """Get list of startup programs"""
        startup_programs = []
        
        try:
            # Query Windows startup programs
            result = subprocess.run([
                'wmic', 'startup', 'get', 'Name,Command,Location'
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                for line in lines[1:]:  # Skip header
                    if line.strip():
                        parts = line.strip().split(maxsplit=2)
                        if len(parts) >= 2:
                            startup_programs.append({
                                'name': parts[0],
                                'command': parts[1] if len(parts) > 1 else '',
                                'location': parts[2] if len(parts) > 2 else ''
                            })
                            
        except Exception as e:
            self.logger.error(f"Failed to get startup programs: {e}")
        
        return startup_programs
    
    def optimize_process_affinity(self) -> int:
        """Optimize CPU affinity for better performance"""
        optimized = 0
        cpu_count = psutil.cpu_count()
        
        if cpu_count <= 2:
            return 0  # Don't optimize on systems with too few cores
        
        try:
            # Get high-priority processes that could benefit from dedicated cores
            high_priority_procs = []
            for proc_info in self.get_all_processes():
                if (proc_info.cpu_percent > 15 and 
                    any(app in proc_info.name.lower() for app in ['game', 'render', 'encode'])):
                    high_priority_procs.append(proc_info)
            
            # Assign dedicated cores to high-priority processes
            for i, proc_info in enumerate(high_priority_procs[:cpu_count//2]):
                try:
                    proc = psutil.Process(proc_info.pid)
                    # Assign to specific cores
                    core_mask = [i % cpu_count]
                    proc.cpu_affinity(core_mask)
                    optimized += 1
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
                    
        except Exception as e:
            self.logger.error(f"CPU affinity optimization failed: {e}")
        
        if optimized > 0:
            self.logger.info(f"Optimized CPU affinity for {optimized} processes")
        
        return optimized


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    manager = ProcessManager()
    
    print(" PROCESS ANALYSIS:")
    print("=" * 50)
    
    # Get resource hogs
    hogs = manager.get_resource_hogs()
    print(f"Found {len(hogs)} resource-intensive processes:")
    
    for i, proc in enumerate(hogs[:10], 1):
        safe_indicator = "" if proc.safe_to_kill else ""
        print(f"{i:2}. {proc.name:<20} CPU: {proc.cpu_percent:>5.1f}% | RAM: {proc.memory_mb:>6.1f}MB {safe_indicator}")
    
    print(f"\n CLEANUP OPERATIONS:")
    print("=" * 30)
    
    # Clean zombies
    zombies_cleaned = manager.cleanup_zombie_processes()
    print(f"Cleaned {zombies_cleaned} zombie processes")
    
    # Optimize affinity
    affinity_optimized = manager.optimize_process_affinity()
    print(f"Optimized CPU affinity for {affinity_optimized} processes")
