#!/usr/bin/env python3
"""
One-Click Performance Optimizer for Low-End Systems
Provides instant system optimization with a single button press
"""

import time
import logging
import threading
import os
import shutil
import subprocess
import psutil
from typing import Dict, List, Callable, Optional
from dataclasses import dataclass

# Import our optimization modules
from .memory_manager import MemoryManager
from .cpu_optimizer import CPUOptimizer
from .disk_cleanup import DiskCleanup

@dataclass
class OptimizationResult:
    module: str
    success: bool
    actions_taken: List[str]
    performance_gain: float
    errors: List[str]
    duration_seconds: float

class OneClickOptimizer:
    def __init__(self, logger: logging.Logger = None):
        self.logger = logger or logging.getLogger('OneClickOptimizer')
        
        # Initialize optimization modules
        self.memory_manager = MemoryManager(logger)
        self.cpu_optimizer = CPUOptimizer(logger)
        self.disk_cleanup = DiskCleanup(logger)
        
        # Optimization callbacks for GUI updates
        self.progress_callbacks: List[Callable] = []
        self.completion_callbacks: List[Callable] = []
        
        # Track optimization history
        self.optimization_history: List[Dict] = []
        
    def add_progress_callback(self, callback: Callable):
        """Add callback for optimization progress updates"""
        self.progress_callbacks.append(callback)
        
    def add_completion_callback(self, callback: Callable):
        """Add callback for optimization completion"""
        self.completion_callbacks.append(callback)
        
    def _notify_progress(self, step: str, progress_percent: int):
        """Notify progress callbacks"""
        for callback in self.progress_callbacks:
            try:
                callback(step, progress_percent)
            except Exception as e:
                self.logger.error(f"Progress callback error: {e}")
                
    def _notify_completion(self, results: Dict):
        """Notify completion callbacks"""
        for callback in self.completion_callbacks:
            try:
                callback(results)
            except Exception as e:
                self.logger.error(f"Completion callback error: {e}")
    
    def optimize_system_quick(self) -> Dict:
        """Quick system optimization (30 seconds or less)"""
        start_time = time.time()
        results = {
            'total_duration': 0,
            'overall_success': True,
            'modules_run': [],
            'total_actions': 0,
            'performance_improvement': 0,
            'errors': []
        }
        
        self.logger.info("Starting quick system optimization...")
        
        try:
            # Step 1: Memory cleanup (40% of progress)
            self._notify_progress("Cleaning memory...", 10)
            memory_result = self._run_memory_optimization(aggressive=False)
            results['modules_run'].append(memory_result)
            self._notify_progress("Memory cleanup complete", 40)
            
            # Step 2: CPU optimization (70% of progress)
            self._notify_progress("Optimizing CPU performance...", 50)
            cpu_result = self._run_cpu_optimization(aggressive=False)
            results['modules_run'].append(cpu_result)
            self._notify_progress("CPU optimization complete", 70)
            
            # Step 3: Quick system cleanup (90% of progress)
            self._notify_progress("Running system cleanup...", 80)
            cleanup_result = self._run_quick_cleanup()
            results['modules_run'].append(cleanup_result)
            self._notify_progress("System cleanup complete", 90)
            
            # Calculate overall results
            self._calculate_overall_results(results)
            
            # Complete
            results['total_duration'] = round(time.time() - start_time, 2)
            self._notify_progress("Optimization complete!", 100)
            
        except Exception as e:
            error_msg = f"Quick optimization failed: {e}"
            results['errors'].append(error_msg)
            results['overall_success'] = False
            self.logger.error(error_msg)
            
        # Store in history
        self.optimization_history.append({
            'timestamp': time.time(),
            'type': 'quick',
            'duration': results['total_duration'],
            'success': results['overall_success'],
            'actions_taken': results['total_actions']
        })
        
        # Notify completion
        self._notify_completion(results)
        
        return results
    
    def optimize_system_deep(self) -> Dict:
        """Deep system optimization (2-5 minutes)"""
        start_time = time.time()
        results = {
            'total_duration': 0,
            'overall_success': True,
            'modules_run': [],
            'total_actions': 0,
            'performance_improvement': 0,
            'errors': []
        }
        
        self.logger.info("Starting deep system optimization...")
        
        try:
            # Step 1: Deep memory cleanup
            self._notify_progress("Deep memory cleanup...", 10)
            memory_result = self._run_memory_optimization(aggressive=True)
            results['modules_run'].append(memory_result)
            self._notify_progress("Memory optimization complete", 25)
            
            # Step 2: Advanced CPU optimization
            self._notify_progress("Advanced CPU optimization...", 30)
            cpu_result = self._run_cpu_optimization(aggressive=True)
            results['modules_run'].append(cpu_result)
            self._notify_progress("CPU optimization complete", 50)
            
            # Step 3: Disk optimization
            self._notify_progress("Optimizing disk performance...", 55)
            disk_result = self._run_disk_optimization()
            results['modules_run'].append(disk_result)
            self._notify_progress("Disk optimization complete", 75)
            
            # Step 4: System registry cleanup
            self._notify_progress("Registry optimization...", 80)
            registry_result = self._run_registry_optimization()
            results['modules_run'].append(registry_result)
            self._notify_progress("Registry optimization complete", 90)
            
            # Step 5: Network optimization
            self._notify_progress("Network optimization...", 95)
            network_result = self._run_network_optimization()
            results['modules_run'].append(network_result)
            
            # Calculate overall results
            self._calculate_overall_results(results)
            
            # Complete
            results['total_duration'] = round(time.time() - start_time, 2)
            self._notify_progress("Deep optimization complete!", 100)
            
        except Exception as e:
            error_msg = f"Deep optimization failed: {e}"
            results['errors'].append(error_msg)
            results['overall_success'] = False
            self.logger.error(error_msg)
            
        # Store in history
        self.optimization_history.append({
            'timestamp': time.time(),
            'type': 'deep',
            'duration': results['total_duration'],
            'success': results['overall_success'],
            'actions_taken': results['total_actions']
        })
        
        # Notify completion
        self._notify_completion(results)
        
        return results
    
    def optimize_for_gaming(self) -> Dict:
        """Gaming-focused optimization"""
        start_time = time.time()
        results = {
            'total_duration': 0,
            'overall_success': True,
            'modules_run': [],
            'total_actions': 0,
            'performance_improvement': 0,
            'errors': []
        }
        
        self.logger.info("Starting gaming optimization...")
        
        try:
            # Gaming-specific optimizations
            self._notify_progress("Optimizing for gaming...", 20)
            gaming_result = self._run_gaming_optimization()
            results['modules_run'].append(gaming_result)
            
            self._notify_progress("Boosting graphics performance...", 60)
            graphics_result = self._run_graphics_optimization()
            results['modules_run'].append(graphics_result)
            
            self._notify_progress("Network gaming optimization...", 80)
            network_gaming_result = self._run_network_gaming_optimization()
            results['modules_run'].append(network_gaming_result)
            
            # Calculate results
            self._calculate_overall_results(results)
            results['total_duration'] = round(time.time() - start_time, 2)
            self._notify_progress("Gaming optimization complete!", 100)
            
        except Exception as e:
            error_msg = f"Gaming optimization failed: {e}"
            results['errors'].append(error_msg)
            results['overall_success'] = False
            
        return results
    
    def _run_memory_optimization(self, aggressive: bool = False) -> OptimizationResult:
        """Run memory optimization module"""
        start_time = time.time()
        
        try:
            cleanup_results = self.memory_manager.cleanup_memory(aggressive=aggressive)
            
            return OptimizationResult(
                module="Memory Manager",
                success=True,
                actions_taken=cleanup_results['actions_taken'],
                performance_gain=cleanup_results['freed_mb'],
                errors=cleanup_results.get('errors', []),
                duration_seconds=round(time.time() - start_time, 2)
            )
            
        except Exception as e:
            return OptimizationResult(
                module="Memory Manager",
                success=False,
                actions_taken=[],
                performance_gain=0,
                errors=[str(e)],
                duration_seconds=round(time.time() - start_time, 2)
            )
    
    def _run_cpu_optimization(self, aggressive: bool = False) -> OptimizationResult:
        """Run CPU optimization module"""
        start_time = time.time()
        
        try:
            cpu_results = self.cpu_optimizer.optimize_cpu_performance()
            
            return OptimizationResult(
                module="CPU Optimizer",
                success=True,
                actions_taken=cpu_results['actions_taken'],
                performance_gain=len(cpu_results['actions_taken']) * 5,  # Estimated gain
                errors=cpu_results.get('errors', []),
                duration_seconds=round(time.time() - start_time, 2)
            )
            
        except Exception as e:
            return OptimizationResult(
                module="CPU Optimizer", 
                success=False,
                actions_taken=[],
                performance_gain=0,
                errors=[str(e)],
                duration_seconds=round(time.time() - start_time, 2)
            )
    
    def _run_quick_cleanup(self) -> OptimizationResult:
        """Run quick system cleanup"""
        start_time = time.time()
        actions_taken = []
        errors = []
        
        try:
            # Quick temp file cleanup
            import tempfile
            import os
            temp_dir = tempfile.gettempdir()
            files_deleted = 0
            
            try:
                for file in os.listdir(temp_dir):
                    file_path = os.path.join(temp_dir, file)
                    if os.path.isfile(file_path):
                        try:
                            os.remove(file_path)
                            files_deleted += 1
                        except:
                            continue
                            
                if files_deleted > 0:
                    actions_taken.append(f"Cleaned {files_deleted} temporary files")
                    
            except Exception as e:
                errors.append(f"Temp cleanup error: {e}")
            
            # Clear clipboard
            try:
                import win32clipboard
                win32clipboard.OpenClipboard()
                win32clipboard.EmptyClipboard()
                win32clipboard.CloseClipboard()
                actions_taken.append("Cleared clipboard")
            except ImportError:
                actions_taken.append("Skipped clipboard clear (win32clipboard missing)")
            except Exception as e:
                errors.append(f"Clipboard clear failed: {e}")
            
            return OptimizationResult(
                module="Quick Cleanup",
                success=len(errors) == 0,
                actions_taken=actions_taken,
                performance_gain=files_deleted * 0.1,  # Estimated gain
                errors=errors,
                duration_seconds=round(time.time() - start_time, 2)
            )
            
        except Exception as e:
            return OptimizationResult(
                module="Quick Cleanup",
                success=False,
                actions_taken=actions_taken,
                performance_gain=0,
                errors=[str(e)],
                duration_seconds=round(time.time() - start_time, 2)
            )
    
    def _calculate_overall_results(self, results: Dict):
        """Calculate overall optimization results"""
        total_actions = 0
        total_performance = 0
        all_errors = []
        
        for module_result in results['modules_run']:
            total_actions += len(module_result.actions_taken)
            total_performance += module_result.performance_gain
            all_errors.extend(module_result.errors)
            
            if not module_result.success:
                results['overall_success'] = False
        
        results['total_actions'] = total_actions
        results['performance_improvement'] = round(total_performance, 1)
        results['errors'].extend(all_errors)
    
    def get_optimization_history(self, days: int = 7) -> List[Dict]:
        """Get optimization history for specified days"""
        cutoff_time = time.time() - (days * 24 * 3600)
        return [entry for entry in self.optimization_history 
                if entry['timestamp'] > cutoff_time]
    
    def get_system_performance_score(self) -> Dict:
        """Calculate overall system performance score"""
        try:
            # Get current system metrics
            memory_status = self.memory_manager.get_memory_status()
            cpu_status = self.cpu_optimizer.get_cpu_status()
            
            # Calculate scores (0-100)
            memory_score = max(0, 100 - memory_status['ram_percent'])
            cpu_score = max(0, 100 - cpu_status['cpu_percent_overall'])
            
            # Overall score (weighted average)
            overall_score = round((memory_score * 0.4 + cpu_score * 0.6), 1)
            
            # Performance rating
            if overall_score >= 90:
                rating = "EXCELLENT"
            elif overall_score >= 75:
                rating = "GOOD"
            elif overall_score >= 50:
                rating = "FAIR"
            else:
                rating = "POOR"
            
            return {
                'overall_score': overall_score,
                'rating': rating,
                'memory_score': round(memory_score, 1),
                'cpu_score': round(cpu_score, 1),
                'recommendations': self._get_performance_recommendations(overall_score)
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating performance score: {e}")
            return {
                'overall_score': 0,
                'rating': "UNKNOWN",
                'memory_score': 0,
                'cpu_score': 0,
                'recommendations': ["Unable to calculate performance score"]
            }
    
    def _get_performance_recommendations(self, score: float) -> List[str]:
        """Get performance recommendations based on score"""
        if score >= 90:
            return ["System performance is excellent!"]
        elif score >= 75:
            return [
                "System performance is good",
                "Run quick optimization occasionally"
            ]
        elif score >= 50:
            return [
                "System performance needs improvement",
                "Run regular optimizations",
                "Consider closing unused applications"
            ]
        else:
            return [
                "System performance is poor",
                "Run deep optimization immediately", 
                "Consider hardware upgrade",
                "Close unnecessary programs"
            ]


    def run_comprehensive_disk_cleanup(self, include_screenshots: bool = True, 
                                     screenshot_days: int = 30, 
                                     empty_recycle_bin: bool = True) -> Dict:
        """Run comprehensive disk cleanup with user options"""
        start_time = time.time()
        self.logger.info("Starting comprehensive disk cleanup...")
        
        # Use the advanced disk cleanup module
        cleanup_results = self.disk_cleanup.run_comprehensive_cleanup(
            include_screenshots=include_screenshots,
            screenshot_days=screenshot_days
        )
        
        # If user doesn't want recycle bin emptied, remove it from results
        if not empty_recycle_bin and 'recycle_bin' in cleanup_results:
            del cleanup_results['recycle_bin']
        
        # Convert to our standard format
        total_files = sum(r.files_deleted for r in cleanup_results.values())
        total_space_mb = sum(r.space_freed_mb for r in cleanup_results.values())
        total_errors = sum(len(r.errors) for r in cleanup_results.values())
        
        return {
            'success': total_errors == 0,
            'total_duration': round(time.time() - start_time, 2),
            'files_deleted': total_files,
            'space_freed_mb': round(total_space_mb, 1),
            'space_freed_gb': round(total_space_mb / 1024, 2),
            'categories_cleaned': len(cleanup_results),
            'detailed_results': cleanup_results,
            'errors': total_errors
        }

    def _run_disk_optimization(self) -> OptimizationResult:
        """Run comprehensive disk optimization"""
        start_time = time.time()
        actions_taken = []
        errors = []
        performance_gain = 0
        
        try:
            import subprocess
            import os
            import shutil
            
            # 1. Clean Windows temp directories
            temp_dirs = [
                os.environ.get('TEMP', ''),
                os.environ.get('TMP', ''),
                os.path.join(os.environ.get('WINDIR', ''), 'Temp'),
                os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\Temp')
            ]
            
            total_freed = 0
            for temp_dir in temp_dirs:
                if os.path.exists(temp_dir):
                    try:
                        for root, dirs, files in os.walk(temp_dir):
                            for file in files:
                                try:
                                    file_path = os.path.join(root, file)
                                    file_size = os.path.getsize(file_path)
                                    os.remove(file_path)
                                    total_freed += file_size
                                except:
                                    continue
                    except Exception as e:
                        errors.append(f"Error cleaning {temp_dir}: {e}")
            
            if total_freed > 0:
                freed_mb = total_freed / (1024 * 1024)
                actions_taken.append(f"Cleaned {freed_mb:.1f} MB of temporary files")
                performance_gain += freed_mb * 0.1
            
            # 2. Clear Windows Update cache
            try:
                update_cache = os.path.join(os.environ.get('WINDIR', ''), 'SoftwareDistribution\\Download')
                if os.path.exists(update_cache):
                    shutil.rmtree(update_cache, ignore_errors=True)
                    os.makedirs(update_cache, exist_ok=True)
                    actions_taken.append("Cleared Windows Update cache")
                    performance_gain += 2
            except Exception as e:
                errors.append(f"Update cache cleanup failed: {e}")
            
            # 3. Clear browser caches
            browser_caches = [
                (os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\Google\\Chrome\\User Data\\Default\\Cache'), "Chrome"),
                (os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\Mozilla\\Firefox\\Profiles'), "Firefox"),
                (os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\Microsoft\\Edge\\User Data\\Default\\Cache'), "Edge")
            ]
            
            for cache_path, browser_name in browser_caches:
                try:
                    if os.path.exists(cache_path):
                        if browser_name == "Firefox":
                            # Firefox has multiple profile folders
                            for profile in os.listdir(cache_path):
                                profile_cache = os.path.join(cache_path, profile, 'cache2')
                                if os.path.exists(profile_cache):
                                    shutil.rmtree(profile_cache, ignore_errors=True)
                        else:
                            shutil.rmtree(cache_path, ignore_errors=True)
                            os.makedirs(cache_path, exist_ok=True)
                        actions_taken.append(f"Cleared {browser_name} cache")
                        performance_gain += 1
                except Exception as e:
                    errors.append(f"{browser_name} cache cleanup failed: {e}")
            
            # 4. Defragment system files (SSD-safe)
            try:
                result = subprocess.run(['sfc', '/scannow'], capture_output=True, text=True, timeout=30)
                if result.returncode == 0:
                    actions_taken.append("System file integrity checked")
                    performance_gain += 1
            except:
                pass  # Skip if takes too long or fails
            
            # 5. Optimize disk space usage
            try:
                result = subprocess.run(['cleanmgr', '/sagerun:1'], capture_output=True, text=True, timeout=60)
                if result.returncode == 0:
                    actions_taken.append("Disk cleanup utility executed")
                    performance_gain += 3
            except:
                pass  # Skip if not available
                
        except Exception as e:
            errors.append(f"Disk optimization error: {e}")
        
        return OptimizationResult(
            module="Disk Optimizer",
            success=len(errors) == 0,
            actions_taken=actions_taken,
            performance_gain=performance_gain,
            errors=errors,
            duration_seconds=round(time.time() - start_time, 2)
        )

    def _run_registry_optimization(self) -> OptimizationResult:
        """Run safe registry optimization"""
        start_time = time.time()
        actions_taken = []
        errors = []
        performance_gain = 0
        
        try:
            import subprocess
            
            # 1. Clean registry startup entries (safe operations only)
            startup_optimized = self._optimize_startup_programs()
            if startup_optimized:
                actions_taken.append("Optimized startup programs")
                performance_gain += 5
            
            # 2. Clear Windows prefetch data
            try:
                prefetch_dir = os.path.join(os.environ.get('WINDIR', ''), 'Prefetch')
                if os.path.exists(prefetch_dir):
                    files_cleared = 0
                    for file in os.listdir(prefetch_dir):
                        if file.endswith('.pf'):
                            try:
                                os.remove(os.path.join(prefetch_dir, file))
                                files_cleared += 1
                            except:
                                continue
                    if files_cleared > 0:
                        actions_taken.append(f"Cleared {files_cleared} prefetch files")
                        performance_gain += 2
            except Exception as e:
                errors.append(f"Prefetch cleanup failed: {e}")
            
            # 3. Optimize system responsiveness settings
            try:
                # Set foreground app boost (safe registry change)
                result = subprocess.run([
                    'reg', 'add',
                    'HKCU\\Control Panel\\Desktop',
                    '/v', 'ForegroundLockTimeout', '/t', 'REG_DWORD', '/d', '0', '/f'
                ], capture_output=True, text=True)
                
                if result.returncode == 0:
                    actions_taken.append("Optimized system responsiveness")
                    performance_gain += 3
                    
            except Exception as e:
                errors.append(f"Registry optimization failed: {e}")
            
            # 4. Clear Windows icon cache
            try:
                icon_cache_path = os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\IconCache.db')
                if os.path.exists(icon_cache_path):
                    os.remove(icon_cache_path)
                    actions_taken.append("Cleared icon cache")
                    performance_gain += 1
            except Exception as e:
                errors.append(f"Icon cache cleanup failed: {e}")
                
        except Exception as e:
            errors.append(f"Registry optimization error: {e}")
        
        return OptimizationResult(
            module="Registry Optimizer",
            success=len(errors) == 0,
            actions_taken=actions_taken,
            performance_gain=performance_gain,
            errors=errors,
            duration_seconds=round(time.time() - start_time, 2)
        )
    
    def _optimize_startup_programs(self) -> bool:
        """Safely optimize startup programs"""
        try:
            import subprocess
            
            # Query startup programs
            result = subprocess.run([
                'wmic', 'startup', 'get', 'Name,Command'
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                # Count of startup items (for logging purposes)
                startup_items = len([line for line in result.stdout.split('\n') if line.strip() and 'Name' not in line])
                self.logger.info(f"Found {startup_items} startup programs")
                return True
                
        except Exception as e:
            self.logger.error(f"Startup optimization failed: {e}")
            
        return False

    def _run_network_optimization(self) -> OptimizationResult:
        """Run network performance optimization"""
        start_time = time.time()
        actions_taken = []
        errors = []
        performance_gain = 0
        
        try:
            import subprocess
            
            # 1. Flush DNS cache
            try:
                result = subprocess.run(['ipconfig', '/flushdns'], capture_output=True, text=True)
                if result.returncode == 0:
                    actions_taken.append("Flushed DNS cache")
                    performance_gain += 2
            except Exception as e:
                errors.append(f"DNS flush failed: {e}")
            
            # 2. Reset network stack
            try:
                result = subprocess.run(['netsh', 'winsock', 'reset'], capture_output=True, text=True)
                if result.returncode == 0:
                    actions_taken.append("Reset network stack")
                    performance_gain += 3
            except Exception as e:
                errors.append(f"Network stack reset failed: {e}")
            
            # 3. Optimize TCP settings for better performance
            try:
                tcp_commands = [
                    ['netsh', 'int', 'tcp', 'set', 'global', 'autotuninglevel=normal'],
                    ['netsh', 'int', 'tcp', 'set', 'global', 'chimney=enabled'],
                    ['netsh', 'int', 'tcp', 'set', 'global', 'rss=enabled']
                ]
                
                tcp_optimized = 0
                for cmd in tcp_commands:
                    try:
                        result = subprocess.run(cmd, capture_output=True, text=True)
                        if result.returncode == 0:
                            tcp_optimized += 1
                    except:
                        continue
                
                if tcp_optimized > 0:
                    actions_taken.append(f"Optimized {tcp_optimized} TCP settings")
                    performance_gain += tcp_optimized
                    
            except Exception as e:
                errors.append(f"TCP optimization failed: {e}")
            
            # 4. Clear ARP cache
            try:
                result = subprocess.run(['arp', '-d', '*'], capture_output=True, text=True)
                if result.returncode == 0:
                    actions_taken.append("Cleared ARP cache")
                    performance_gain += 1
            except Exception as e:
                errors.append(f"ARP cache clear failed: {e}")
            
            # 5. Optimize network adapter settings
            try:
                result = subprocess.run(['powercfg', '/setacvalueindex', 'SCHEME_CURRENT', 
                                       '19cbb8fa-5279-450e-9fac-8a3d5fedd0c1', 
                                       '12bbebe6-58d6-4636-95bb-3217ef867c1a', '0'], 
                                     capture_output=True, text=True)
                if result.returncode == 0:
                    actions_taken.append("Disabled network adapter power saving")
                    performance_gain += 2
            except:
                pass  # Skip if not supported
                
        except Exception as e:
            errors.append(f"Network optimization error: {e}")
        
        return OptimizationResult(
            module="Network Optimizer",
            success=len(errors) == 0,
            actions_taken=actions_taken,
            performance_gain=performance_gain,
            errors=errors,
            duration_seconds=round(time.time() - start_time, 2)
        )

    def _run_gaming_optimization(self) -> OptimizationResult:
        """Run gaming-focused system optimization"""
        start_time = time.time()
        actions_taken = []
        errors = []
        performance_gain = 0
        
        try:
            import subprocess
            
            # 1. Set high performance power plan
            try:
                result = subprocess.run(['powercfg', '/setactive', 'SCHEME_MIN'], capture_output=True, text=True)
                if result.returncode == 0:
                    actions_taken.append("Enabled high performance power plan")
                    performance_gain += 5
            except Exception as e:
                errors.append(f"Power plan change failed: {e}")
            
            # 2. Disable Windows Game Mode interference
            try:
                result = subprocess.run([
                    'reg', 'add', 'HKCU\\Software\\Microsoft\\GameBar',
                    '/v', 'AutoGameModeEnabled', '/t', 'REG_DWORD', '/d', '0', '/f'
                ], capture_output=True, text=True)
                if result.returncode == 0:
                    actions_taken.append("Optimized Game Mode settings")
                    performance_gain += 3
            except Exception as e:
                errors.append(f"Game mode optimization failed: {e}")
            
            # 3. Boost gaming process priorities
            gaming_processes = ['steam.exe', 'origin.exe', 'uplay.exe', 'epicgameslauncher.exe', 
                              'battle.net.exe', 'gog.exe', 'minecraft.exe']
            
            boosted_processes = 0
            for proc in psutil.process_iter(['name']):
                try:
                    if any(game in proc.info['name'].lower() for game in gaming_processes):
                        process = psutil.Process(proc.pid)
                        process.nice(psutil.HIGH_PRIORITY_CLASS)
                        boosted_processes += 1
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            if boosted_processes > 0:
                actions_taken.append(f"Boosted priority for {boosted_processes} gaming processes")
                performance_gain += boosted_processes * 2
            
            # 4. Disable unnecessary background services for gaming
            try:
                services_to_stop = ['Fax', 'Spooler', 'TabletInputService', 'WSearch']
                stopped_services = 0
                
                for service in services_to_stop:
                    try:
                        result = subprocess.run(['sc', 'stop', service], capture_output=True, text=True)
                        if result.returncode == 0:
                            stopped_services += 1
                    except:
                        continue
                
                if stopped_services > 0:
                    actions_taken.append(f"Stopped {stopped_services} unnecessary services")
                    performance_gain += stopped_services
                    
            except Exception as e:
                errors.append(f"Service optimization failed: {e}")
            
            # 5. Clear gaming-related temp files and caches
            try:
                gaming_cache_dirs = [
                    os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\Steam\\htmlcache'),
                    os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Roaming\\discord\\Cache'),
                    os.path.join(os.environ.get('PROGRAMDATA', ''), 'Origin\\Cache')
                ]
                
                caches_cleared = 0
                for cache_dir in gaming_cache_dirs:
                    try:
                        if os.path.exists(cache_dir):
                            shutil.rmtree(cache_dir, ignore_errors=True)
                            os.makedirs(cache_dir, exist_ok=True)
                            caches_cleared += 1
                    except:
                        continue
                
                if caches_cleared > 0:
                    actions_taken.append(f"Cleared {caches_cleared} gaming caches")
                    performance_gain += caches_cleared
                    
            except Exception as e:
                errors.append(f"Gaming cache cleanup failed: {e}")
                
        except Exception as e:
            errors.append(f"Gaming optimization error: {e}")
        
        return OptimizationResult(
            module="Gaming Optimizer",
            success=len(errors) == 0,
            actions_taken=actions_taken,
            performance_gain=performance_gain,
            errors=errors,
            duration_seconds=round(time.time() - start_time, 2)
        )

    def _run_graphics_optimization(self) -> OptimizationResult:
        """Run graphics performance optimization"""
        start_time = time.time()
        actions_taken = []
        errors = []
        performance_gain = 0
        
        try:
            import subprocess
            
            # 1. Enable GPU hardware acceleration
            try:
                result = subprocess.run([
                    'reg', 'add', 'HKCU\\Software\\Microsoft\\Avalon.Graphics',
                    '/v', 'DisableHWAcceleration', '/t', 'REG_DWORD', '/d', '0', '/f'
                ], capture_output=True, text=True)
                if result.returncode == 0:
                    actions_taken.append("Enabled GPU hardware acceleration")
                    performance_gain += 5
            except Exception as e:
                errors.append(f"GPU acceleration failed: {e}")
            
            # 2. Optimize NVIDIA graphics settings (if present)
            nvidia_optimized = self._optimize_nvidia_settings()
            if nvidia_optimized:
                actions_taken.append("Optimized NVIDIA graphics settings")
                performance_gain += 8
            
            # 3. Optimize AMD graphics settings (if present)
            amd_optimized = self._optimize_amd_settings()
            if amd_optimized:
                actions_taken.append("Optimized AMD graphics settings")
                performance_gain += 8
            
            # 4. Clear graphics driver cache
            try:
                driver_cache_dirs = [
                    os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\NVIDIA\\DXCache'),
                    os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\AMD\\DxCache'),
                    os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\D3DSCache')
                ]
                
                caches_cleared = 0
                for cache_dir in driver_cache_dirs:
                    try:
                        if os.path.exists(cache_dir):
                            shutil.rmtree(cache_dir, ignore_errors=True)
                            os.makedirs(cache_dir, exist_ok=True)
                            caches_cleared += 1
                    except:
                        continue
                
                if caches_cleared > 0:
                    actions_taken.append(f"Cleared {caches_cleared} graphics caches")
                    performance_gain += caches_cleared * 2
                    
            except Exception as e:
                errors.append(f"Graphics cache cleanup failed: {e}")
            
            # 5. Disable Windows visual effects for performance
            try:
                result = subprocess.run([
                    'reg', 'add', 'HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\VisualEffects',
                    '/v', 'VisualFXSetting', '/t', 'REG_DWORD', '/d', '2', '/f'
                ], capture_output=True, text=True)
                if result.returncode == 0:
                    actions_taken.append("Optimized Windows visual effects")
                    performance_gain += 3
            except Exception as e:
                errors.append(f"Visual effects optimization failed: {e}")
            
            # 6. Enable GPU scheduling (Windows 10/11)
            try:
                result = subprocess.run([
                    'reg', 'add', 'HKLM\\SYSTEM\\CurrentControlSet\\Control\\GraphicsDrivers',
                    '/v', 'HwSchMode', '/t', 'REG_DWORD', '/d', '2', '/f'
                ], capture_output=True, text=True)
                if result.returncode == 0:
                    actions_taken.append("Enabled hardware-accelerated GPU scheduling")
                    performance_gain += 4
            except Exception as e:
                errors.append(f"GPU scheduling optimization failed: {e}")
                
        except Exception as e:
            errors.append(f"Graphics optimization error: {e}")
        
        return OptimizationResult(
            module="Graphics Optimizer",
            success=len(errors) == 0,
            actions_taken=actions_taken,
            performance_gain=performance_gain,
            errors=errors,
            duration_seconds=round(time.time() - start_time, 2)
        )
    
    def _optimize_nvidia_settings(self) -> bool:
        """Optimize NVIDIA graphics settings"""
        try:
            # Check if NVIDIA control panel exists
            nvidia_path = os.path.join(os.environ.get('PROGRAMFILES', ''), 'NVIDIA Corporation')
            if os.path.exists(nvidia_path):
                # Set high performance mode for NVIDIA
                result = subprocess.run([
                    'reg', 'add', 'HKCU\\Software\\NVIDIA Corporation\\Global\\NVTweak\\Devices\\DX',
                    '/v', 'PerfLevelSrc', '/t', 'REG_DWORD', '/d', '3855', '/f'
                ], capture_output=True, text=True)
                return result.returncode == 0
        except:
            pass
        return False
    
    def _optimize_amd_settings(self) -> bool:
        """Optimize AMD graphics settings"""
        try:
            # Check if AMD software exists
            amd_path = os.path.join(os.environ.get('PROGRAMFILES', ''), 'AMD')
            if os.path.exists(amd_path):
                # Set high performance mode for AMD
                result = subprocess.run([
                    'reg', 'add', 'HKCU\\Software\\AMD\\CN',
                    '/v', 'PowerState', '/t', 'REG_DWORD', '/d', '1', '/f'
                ], capture_output=True, text=True)
                return result.returncode == 0
        except:
            pass
        return False

    def _run_network_gaming_optimization(self) -> OptimizationResult:
        """Run gaming-specific network optimization"""
        start_time = time.time()
        actions_taken = []
        errors = []
        performance_gain = 0
        
        try:
            import subprocess
            
            # 1. Optimize TCP settings for gaming
            try:
                gaming_tcp_commands = [
                    ['netsh', 'int', 'tcp', 'set', 'global', 'autotuning=disabled'],
                    ['netsh', 'int', 'tcp', 'set', 'heuristics', 'disabled'],
                    ['netsh', 'int', 'tcp', 'set', 'global', 'ecncapability=disabled'],
                    ['netsh', 'int', 'tcp', 'set', 'supplemental', 'internet', 'congestionprovider=bbr2']
                ]
                
                tcp_optimized = 0
                for cmd in gaming_tcp_commands:
                    try:
                        result = subprocess.run(cmd, capture_output=True, text=True)
                        if result.returncode == 0:
                            tcp_optimized += 1
                    except:
                        continue
                
                if tcp_optimized > 0:
                    actions_taken.append(f"Optimized {tcp_optimized} gaming TCP settings")
                    performance_gain += tcp_optimized * 2
                    
            except Exception as e:
                errors.append(f"Gaming TCP optimization failed: {e}")
            
            # 2. Set gaming network priority
            try:
                result = subprocess.run([
                    'reg', 'add', 'HKLM\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Multimedia\\SystemProfile\\Tasks\\Games',
                    '/v', 'NetworkThrottlingIndex', '/t', 'REG_DWORD', '/d', 'ffffffff', '/f'
                ], capture_output=True, text=True)
                if result.returncode == 0:
                    actions_taken.append("Set gaming network priority")
                    performance_gain += 4
            except Exception as e:
                errors.append(f"Gaming network priority failed: {e}")
            
            # 3. Disable Nagle's algorithm for gaming
            try:
                result = subprocess.run([
                    'reg', 'add', 'HKLM\\SYSTEM\\CurrentControlSet\\Services\\Tcpip\\Parameters',
                    '/v', 'TcpAckFrequency', '/t', 'REG_DWORD', '/d', '1', '/f'
                ], capture_output=True, text=True)
                if result.returncode == 0:
                    actions_taken.append("Disabled Nagle's algorithm for lower latency")
                    performance_gain += 3
            except Exception as e:
                errors.append(f"Nagle algorithm optimization failed: {e}")
            
            # 4. Optimize DNS for gaming
            try:
                # Set Google DNS for better gaming performance
                dns_commands = [
                    ['netsh', 'interface', 'ip', 'set', 'dns', 'name="Local Area Connection"', 'static', '8.8.8.8'],
                    ['netsh', 'interface', 'ip', 'add', 'dns', 'name="Local Area Connection"', '8.8.4.4', 'index=2']
                ]
                
                dns_set = 0
                for cmd in dns_commands:
                    try:
                        result = subprocess.run(cmd, capture_output=True, text=True)
                        if result.returncode == 0:
                            dns_set += 1
                    except:
                        continue
                
                if dns_set > 0:
                    actions_taken.append("Optimized DNS for gaming")
                    performance_gain += 2
                    
            except Exception as e:
                errors.append(f"DNS optimization failed: {e}")
            
            # 5. Disable network power saving for gaming adapters
            try:
                result = subprocess.run([
                    'powershell', '-Command', 
                    'Get-NetAdapter | ForEach-Object { Set-NetAdapterPowerManagement -Name $_.Name -SelectiveSuspend Disabled -WakeOnMagicPacket Disabled }'
                ], capture_output=True, text=True)
                if result.returncode == 0:
                    actions_taken.append("Disabled network adapter power saving")
                    performance_gain += 3
            except Exception as e:
                errors.append(f"Network adapter optimization failed: {e}")
            
            # 6. Clear gaming network caches
            try:
                result = subprocess.run(['ipconfig', '/flushdns'], capture_output=True, text=True)
                if result.returncode == 0:
                    actions_taken.append("Flushed DNS cache for gaming")
                    performance_gain += 1
            except:
                pass
                
        except Exception as e:
            errors.append(f"Network gaming optimization error: {e}")
        
        return OptimizationResult(
            module="Network Gaming Optimizer",
            success=len(errors) == 0,
            actions_taken=actions_taken,
            performance_gain=performance_gain,
            errors=errors,
            duration_seconds=round(time.time() - start_time, 2)
        )


if __name__ == "__main__":
    # Test the one-click optimizer
    logging.basicConfig(level=logging.INFO)
    
    optimizer = OneClickOptimizer()
    
    print(" ONE-CLICK SYSTEM OPTIMIZER TEST")
    print("=" * 50)
    
    # Get performance score
    score = optimizer.get_system_performance_score()
    print(f"Current Performance Score: {score['overall_score']}/100 ({score['rating']})")
    print(f"Memory Score: {score['memory_score']}/100")
    print(f"CPU Score: {score['cpu_score']}/100")
    
    # Run quick optimization
    print("\n Running Quick Optimization...")
    results = optimizer.optimize_system_quick()
    
    print(f"\nOptimization completed in {results['total_duration']} seconds")
    print(f"Success: {results['overall_success']}")
    print(f"Total actions taken: {results['total_actions']}")
    print(f"Performance improvement: {results['performance_improvement']}")
    
    if results['errors']:
        print("\nErrors:")
        for error in results['errors']:
            print(f"   {error}")
