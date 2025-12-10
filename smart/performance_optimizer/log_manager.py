#!/usr/bin/env python3
"""
Automatic Log Management System
Handles log rotation, cleanup, and size monitoring automatically
"""

import os
import time
import logging
import threading
import gzip
import shutil
import glob
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path
import json

@dataclass
class LogConfig:
    max_file_size_mb: float = 10.0      # Max size per log file
    max_total_size_mb: float = 100.0    # Max total size for all logs
    max_age_days: int = 30              # Max age of log files
    backup_count: int = 5               # Number of backup files to keep
    compress_backups: bool = True       # Compress old log files
    check_interval_minutes: int = 30    # How often to check logs
    auto_cleanup: bool = True           # Enable automatic cleanup

class AutoLogManager:
    def __init__(self, log_directory: str = None, config: LogConfig = None, 
                 logger: logging.Logger = None):
        self.logger = logger or logging.getLogger('AutoLogManager')
        self.config = config or LogConfig()
        
        # Set default log directory
        self.log_directory = log_directory or self._get_default_log_directory()
        
        # Ensure log directory exists
        os.makedirs(self.log_directory, exist_ok=True)
        
        # Monitoring state
        self.is_monitoring = False
        self.monitor_thread = None
        self.last_cleanup_time = 0
        
        # Statistics
        self.cleanup_stats = {
            'files_cleaned': 0,
            'space_freed_mb': 0.0,
            'last_cleanup': None,
            'cleanup_count': 0
        }
        
        # Start automatic monitoring if enabled
        if self.config.auto_cleanup:
            self.start_monitoring()
    
    def _get_default_log_directory(self) -> str:
        """Get default log directory path"""
        # Use application directory or temp directory
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        log_dir = os.path.join(app_dir, 'logs')
        
        # Fallback to temp directory if app directory not writable
        if not os.access(os.path.dirname(log_dir), os.W_OK):
            log_dir = os.path.join(os.environ.get('TEMP', '/tmp'), 'system_optimizer_logs')
        
        return log_dir
    
    def start_monitoring(self):
        """Start automatic log monitoring and cleanup"""
        if self.is_monitoring:
            return
        
        self.is_monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitor_thread.start()
        
        self.logger.info("Started automatic log monitoring")
        self.logger.info(f"   Log directory: {self.log_directory}")
        self.logger.info(f"   Max file size: {self.config.max_file_size_mb} MB")
        self.logger.info(f"   Max total size: {self.config.max_total_size_mb} MB")
        self.logger.info(f"   Check interval: {self.config.check_interval_minutes} minutes")
    
    def stop_monitoring(self):
        """Stop automatic log monitoring"""
        self.is_monitoring = False
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
        self.logger.info("Stopped automatic log monitoring")
    
    def _monitoring_loop(self):
        """Main monitoring loop that runs in background"""
        while self.is_monitoring:
            try:
                # Check if cleanup is needed
                if self._should_cleanup():
                    self._perform_automatic_cleanup()
                
                # Sleep until next check
                for _ in range(self.config.check_interval_minutes * 60):
                    if not self.is_monitoring:
                        break
                    time.sleep(1)
                    
            except Exception as e:
                self.logger.error(f"Error in log monitoring loop: {e}")
                time.sleep(60)  # Wait a minute before retrying
    
    def _should_cleanup(self) -> bool:
        """Determine if automatic cleanup should be performed"""
        try:
            # Check total log directory size
            total_size_mb = self._get_directory_size_mb(self.log_directory)
            
            if total_size_mb > self.config.max_total_size_mb:
                self.logger.info(f" Log directory size ({total_size_mb:.1f} MB) exceeds limit ({self.config.max_total_size_mb} MB)")
                return True
            
            # Check individual file sizes
            large_files = self._get_large_log_files()
            if large_files:
                self.logger.info(f" Found {len(large_files)} log files exceeding size limit")
                return True
            
            # Check file ages
            old_files = self._get_old_log_files()
            if old_files:
                self.logger.info(f" Found {len(old_files)} log files exceeding age limit")
                return True
            
            # Check time since last cleanup
            time_since_cleanup = time.time() - self.last_cleanup_time
            if time_since_cleanup > (24 * 3600):  # Daily cleanup
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error checking cleanup conditions: {e}")
            return False
    
    def _perform_automatic_cleanup(self):
        """Perform automatic log cleanup"""
        self.logger.info("Starting automatic log cleanup...")
        
        try:
            cleanup_results = {
                'files_rotated': 0,
                'files_compressed': 0,
                'files_deleted': 0,
                'space_freed_mb': 0.0,
                'errors': []
            }
            
            # 1. Rotate large log files
            large_files = self._get_large_log_files()
            for file_path, size_mb in large_files:
                try:
                    if self._rotate_log_file(file_path):
                        cleanup_results['files_rotated'] += 1
                        cleanup_results['space_freed_mb'] += size_mb
                except Exception as e:
                    cleanup_results['errors'].append(f"Rotation failed for {file_path}: {e}")
            
            # 2. Compress old backup files
            backup_files = self._get_uncompressed_backups()
            for backup_file in backup_files:
                try:
                    if self._compress_log_file(backup_file):
                        cleanup_results['files_compressed'] += 1
                except Exception as e:
                    cleanup_results['errors'].append(f"Compression failed for {backup_file}: {e}")
            
            # 3. Delete very old files
            old_files = self._get_old_log_files()
            for file_path, age_days in old_files:
                try:
                    file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
                    os.remove(file_path)
                    cleanup_results['files_deleted'] += 1
                    cleanup_results['space_freed_mb'] += file_size_mb
                except Exception as e:
                    cleanup_results['errors'].append(f"Deletion failed for {file_path}: {e}")
            
            # 4. Enforce backup count limits
            self._enforce_backup_limits()
            
            # 5. Clean up empty directories
            self._cleanup_empty_directories()
            
            # Update statistics
            self.cleanup_stats['files_cleaned'] += (cleanup_results['files_rotated'] + 
                                                   cleanup_results['files_compressed'] + 
                                                   cleanup_results['files_deleted'])
            self.cleanup_stats['space_freed_mb'] += cleanup_results['space_freed_mb']
            self.cleanup_stats['last_cleanup'] = time.time()
            self.cleanup_stats['cleanup_count'] += 1
            self.last_cleanup_time = time.time()
            
            # Log results
            if cleanup_results['files_rotated'] + cleanup_results['files_compressed'] + cleanup_results['files_deleted'] > 0:
                self.logger.info("Automatic log cleanup completed:")
                self.logger.info(f"    Files rotated: {cleanup_results['files_rotated']}")
                self.logger.info(f"    Files compressed: {cleanup_results['files_compressed']}")
                self.logger.info(f"    Files deleted: {cleanup_results['files_deleted']}")
                self.logger.info(f"    Space freed: {cleanup_results['space_freed_mb']:.1f} MB")
                
                if cleanup_results['errors']:
                    self.logger.warning(f"    Errors: {len(cleanup_results['errors'])}")
            else:
                self.logger.info("Log cleanup completed - no action needed")
                
        except Exception as e:
            self.logger.error(f"Automatic log cleanup failed: {e}")
    
    def _get_directory_size_mb(self, directory: str) -> float:
        """Get total size of directory in MB"""
        total_size = 0
        try:
            for dirpath, dirnames, filenames in os.walk(directory):
                for filename in filenames:
                    file_path = os.path.join(dirpath, filename)
                    try:
                        total_size += os.path.getsize(file_path)
                    except (OSError, FileNotFoundError):
                        continue
        except Exception:
            pass
        return total_size / (1024 * 1024)
    
    def _get_large_log_files(self) -> List[Tuple[str, float]]:
        """Get log files that exceed size limit"""
        large_files = []
        
        try:
            for file_path in glob.glob(os.path.join(self.log_directory, "*.log")):
                try:
                    size_mb = os.path.getsize(file_path) / (1024 * 1024)
                    if size_mb > self.config.max_file_size_mb:
                        large_files.append((file_path, size_mb))
                except (OSError, FileNotFoundError):
                    continue
        except Exception as e:
            self.logger.error(f"Error scanning for large files: {e}")
        
        return large_files
    
    def _get_old_log_files(self) -> List[Tuple[str, int]]:
        """Get log files that exceed age limit"""
        old_files = []
        cutoff_time = time.time() - (self.config.max_age_days * 24 * 3600)
        
        try:
            pattern = os.path.join(self.log_directory, "*.log*")
            for file_path in glob.glob(pattern):
                try:
                    file_mtime = os.path.getmtime(file_path)
                    if file_mtime < cutoff_time:
                        age_days = int((time.time() - file_mtime) / (24 * 3600))
                        old_files.append((file_path, age_days))
                except (OSError, FileNotFoundError):
                    continue
        except Exception as e:
            self.logger.error(f"Error scanning for old files: {e}")
        
        return old_files
    
    def _get_uncompressed_backups(self) -> List[str]:
        """Get backup log files that are not compressed"""
        backup_files = []
        
        try:
            # Look for .log.1, .log.2, etc. files
            pattern = os.path.join(self.log_directory, "*.log.[0-9]*")
            for file_path in glob.glob(pattern):
                if not file_path.endswith('.gz'):
                    # Check if file is older than 1 hour (to avoid compressing active files)
                    try:
                        if time.time() - os.path.getmtime(file_path) > 3600:
                            backup_files.append(file_path)
                    except (OSError, FileNotFoundError):
                        continue
        except Exception as e:
            self.logger.error(f"Error scanning for backup files: {e}")
        
        return backup_files
    
    def _rotate_log_file(self, file_path: str) -> bool:
        """Rotate a log file"""
        try:
            base_path = file_path.rsplit('.log', 1)[0] + '.log'
            
            # Shift existing backups
            for i in range(self.config.backup_count - 1, 0, -1):
                old_backup = f"{base_path}.{i}"
                new_backup = f"{base_path}.{i + 1}"
                
                if os.path.exists(old_backup):
                    if os.path.exists(new_backup):
                        os.remove(new_backup)
                    os.rename(old_backup, new_backup)
            
            # Create new backup from current file
            if os.path.exists(file_path):
                backup_path = f"{base_path}.1"
                shutil.copy2(file_path, backup_path)
                
                # Clear current log file
                with open(file_path, 'w') as f:
                    f.truncate(0)
                
                self.logger.info(f"Rotated log file: {os.path.basename(file_path)}")
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to rotate {file_path}: {e}")
            
        return False
    
    def _compress_log_file(self, file_path: str) -> bool:
        """Compress a log file using gzip"""
        try:
            compressed_path = f"{file_path}.gz"
            
            with open(file_path, 'rb') as f_in:
                with gzip.open(compressed_path, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            
            # Remove original file
            os.remove(file_path)
            
            self.logger.debug(f" Compressed log file: {os.path.basename(file_path)}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to compress {file_path}: {e}")
            return False
    
    def _enforce_backup_limits(self):
        """Enforce backup count limits"""
        try:
            # Find all backup files
            pattern = os.path.join(self.log_directory, "*.log.[0-9]*")
            backup_files = glob.glob(pattern)
            
            # Group by base name
            backup_groups = {}
            for file_path in backup_files:
                # Extract base name and backup number
                parts = file_path.split('.')
                if len(parts) >= 3:
                    base_name = '.'.join(parts[:-1])
                    try:
                        backup_num = int(parts[-1])
                        if base_name not in backup_groups:
                            backup_groups[base_name] = []
                        backup_groups[base_name].append((backup_num, file_path))
                    except ValueError:
                        continue
            
            # Remove excess backups
            for base_name, backups in backup_groups.items():
                backups.sort(key=lambda x: x[0], reverse=True)  # Sort by backup number, newest first
                
                if len(backups) > self.config.backup_count:
                    excess_backups = backups[self.config.backup_count:]
                    for _, file_path in excess_backups:
                        try:
                            os.remove(file_path)
                            self.logger.debug(f" Removed excess backup: {os.path.basename(file_path)}")
                        except OSError:
                            continue
                            
        except Exception as e:
            self.logger.error(f"Failed to enforce backup limits: {e}")
    
    def _cleanup_empty_directories(self):
        """Remove empty subdirectories in log directory"""
        try:
            for root, dirs, files in os.walk(self.log_directory, topdown=False):
                for dir_name in dirs:
                    dir_path = os.path.join(root, dir_name)
                    try:
                        if not os.listdir(dir_path):  # Empty directory
                            os.rmdir(dir_path)
                            self.logger.debug(f" Removed empty directory: {dir_name}")
                    except OSError:
                        continue
        except Exception as e:
            self.logger.error(f"Failed to cleanup empty directories: {e}")
    
    def manual_cleanup(self) -> Dict:
        """Manually trigger log cleanup and return results"""
        self.logger.info("Starting manual log cleanup...")
        
        start_time = time.time()
        
        # Force cleanup regardless of conditions
        original_auto_cleanup = self.config.auto_cleanup
        self.config.auto_cleanup = True
        
        try:
            self._perform_automatic_cleanup()
            
            duration = time.time() - start_time
            
            return {
                'success': True,
                'duration_seconds': round(duration, 2),
                'files_cleaned': self.cleanup_stats['files_cleaned'],
                'space_freed_mb': round(self.cleanup_stats['space_freed_mb'], 1),
                'cleanup_count': self.cleanup_stats['cleanup_count'],
                'last_cleanup': self.cleanup_stats['last_cleanup']
            }
            
        finally:
            self.config.auto_cleanup = original_auto_cleanup
    
    def get_log_statistics(self) -> Dict:
        """Get current log directory statistics"""
        try:
            stats = {
                'log_directory': self.log_directory,
                'total_size_mb': round(self._get_directory_size_mb(self.log_directory), 1),
                'file_count': 0,
                'oldest_file_age_days': 0,
                'largest_file_mb': 0,
                'cleanup_stats': self.cleanup_stats.copy(),
                'monitoring_active': self.is_monitoring,
                'config': {
                    'max_file_size_mb': self.config.max_file_size_mb,
                    'max_total_size_mb': self.config.max_total_size_mb,
                    'max_age_days': self.config.max_age_days,
                    'auto_cleanup': self.config.auto_cleanup
                }
            }
            
            # Count files and get details
            current_time = time.time()
            oldest_time = current_time
            largest_size = 0
            
            pattern = os.path.join(self.log_directory, "*")
            for file_path in glob.glob(pattern):
                if os.path.isfile(file_path):
                    stats['file_count'] += 1
                    
                    try:
                        file_size = os.path.getsize(file_path)
                        file_mtime = os.path.getmtime(file_path)
                        
                        if file_size > largest_size:
                            largest_size = file_size
                        
                        if file_mtime < oldest_time:
                            oldest_time = file_mtime
                            
                    except (OSError, FileNotFoundError):
                        continue
            
            stats['largest_file_mb'] = round(largest_size / (1024 * 1024), 1)
            stats['oldest_file_age_days'] = int((current_time - oldest_time) / (24 * 3600))
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Failed to get log statistics: {e}")
            return {'error': str(e)}
    
    def update_config(self, new_config: Dict):
        """Update log management configuration"""
        try:
            if 'max_file_size_mb' in new_config:
                self.config.max_file_size_mb = float(new_config['max_file_size_mb'])
            
            if 'max_total_size_mb' in new_config:
                self.config.max_total_size_mb = float(new_config['max_total_size_mb'])
            
            if 'max_age_days' in new_config:
                self.config.max_age_days = int(new_config['max_age_days'])
            
            if 'backup_count' in new_config:
                self.config.backup_count = int(new_config['backup_count'])
            
            if 'check_interval_minutes' in new_config:
                self.config.check_interval_minutes = int(new_config['check_interval_minutes'])
            
            if 'auto_cleanup' in new_config:
                was_monitoring = self.is_monitoring
                self.config.auto_cleanup = bool(new_config['auto_cleanup'])
                
                # Restart monitoring if needed
                if self.config.auto_cleanup and not was_monitoring:
                    self.start_monitoring()
                elif not self.config.auto_cleanup and was_monitoring:
                    self.stop_monitoring()
            
            self.logger.info("Log management configuration updated")
            
        except Exception as e:
            self.logger.error(f"Failed to update log config: {e}")


# Example usage and testing
if __name__ == "__main__":
    import tempfile
    
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    # Create test log directory
    test_log_dir = os.path.join(tempfile.gettempdir(), 'test_logs')
    
    # Custom config for testing
    config = LogConfig(
        max_file_size_mb=1.0,      # 1MB limit for testing
        max_total_size_mb=5.0,     # 5MB total limit
        max_age_days=1,            # 1 day age limit
        check_interval_minutes=1   # Check every minute
    )
    
    # Create log manager
    log_manager = AutoLogManager(log_directory=test_log_dir, config=config)
    
    print("Started AUTO LOG MANAGER TEST")
    print("=" * 40)
    
    # Display initial stats
    stats = log_manager.get_log_statistics()
    print(f" Log Directory: {stats['log_directory']}")
    print(f" Total Size: {stats['total_size_mb']} MB")
    print(f" File Count: {stats['file_count']}")
    print(f"Started Monitoring: {'Active' if stats['monitoring_active'] else 'Inactive'}")
    
    # Create some test log files
    print("\n Creating test log files...")
    for i in range(3):
        test_file = os.path.join(test_log_dir, f'test_{i}.log')
        with open(test_file, 'w') as f:
            f.write("Test log data\n" * 1000)  # Create some content
    
    # Manual cleanup test
    print("\nCleaning Running manual cleanup...")
    cleanup_results = log_manager.manual_cleanup()
    print(f"Done Cleanup completed in {cleanup_results['duration_seconds']}s")
    
    # Display final stats
    final_stats = log_manager.get_log_statistics()
    print(f"\n FINAL STATS:")
    print(f" Total Size: {final_stats['total_size_mb']} MB")
    print(f" File Count: {final_stats['file_count']}")
    print(f"Cleaning Total Cleanups: {final_stats['cleanup_stats']['cleanup_count']}")
    
    # Cleanup test files
    log_manager.stop_monitoring()
    shutil.rmtree(test_log_dir, ignore_errors=True)
    
    print("\n Log manager test completed!")
