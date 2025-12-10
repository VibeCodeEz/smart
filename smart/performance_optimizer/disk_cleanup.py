#!/usr/bin/env python3
"""
Advanced Disk Cleanup Module
Comprehensive disk space recovery and cleanup utilities
"""

import os
import shutil
import subprocess
import time
import logging
import psutil
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from pathlib import Path
import glob

@dataclass
class CleanupResult:
    category: str
    files_deleted: int
    space_freed_mb: float
    success: bool
    errors: List[str]
    duration_seconds: float

class DiskCleanup:
    def __init__(self, logger: logging.Logger = None):
        self.logger = logger or logging.getLogger('DiskCleanup')
        
        # Common temp directories
        self.temp_directories = [
            os.environ.get('TEMP', ''),
            os.environ.get('TMP', ''),
            os.path.join(os.environ.get('WINDIR', ''), 'Temp'),
            os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\Temp'),
            os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\Microsoft\\Windows\\Temporary Internet Files'),
            os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\Microsoft\\Windows\\INetCache')
        ]
        
        # Screenshot directories
        self.screenshot_directories = [
            os.path.join(os.environ.get('USERPROFILE', ''), 'Desktop'),
            os.path.join(os.environ.get('USERPROFILE', ''), 'Pictures\\Screenshots'),
            os.path.join(os.environ.get('USERPROFILE', ''), 'OneDrive\\Pictures\\Screenshots'),
            os.path.join(os.environ.get('USERPROFILE', ''), 'Documents\\Screenshots'),
            os.path.join(os.environ.get('USERPROFILE', ''), 'Downloads')
        ]
        
        # Screenshot file patterns
        self.screenshot_patterns = [
            'Screenshot*.png', 'Screenshot*.jpg', 'Screenshot*.jpeg',
            'Screen Shot*.png', 'Screen Shot*.jpg',
            'Capture*.png', 'Capture*.jpg',
            '*screenshot*.png', '*screenshot*.jpg',
            'Image_*.png', 'Image_*.jpg',  # Phone screenshots
            'WIN_*.jpg', 'WIN_*.png'  # Windows Game Bar
        ]
        
        # Browser cache directories
        self.browser_caches = [
            # Chrome
            (os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\Google\\Chrome\\User Data\\Default\\Cache'), "Chrome Cache"),
            (os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\Google\\Chrome\\User Data\\Default\\Code Cache'), "Chrome Code Cache"),
            # Firefox
            (os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\Mozilla\\Firefox\\Profiles'), "Firefox Cache"),
            # Edge
            (os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\Microsoft\\Edge\\User Data\\Default\\Cache'), "Edge Cache"),
            # Opera
            (os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Roaming\\Opera Software\\Opera Stable\\Cache'), "Opera Cache"),
        ]
        
        # Windows system cleanup targets
        self.system_cleanup_paths = [
            (os.path.join(os.environ.get('WINDIR', ''), 'SoftwareDistribution\\Download'), "Windows Update Cache"),
            (os.path.join(os.environ.get('WINDIR', ''), 'Downloaded Program Files'), "Downloaded Program Files"),
            (os.path.join(os.environ.get('WINDIR', ''), 'Prefetch'), "Prefetch Files"),
            (os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\CrashDumps'), "Crash Dumps"),
            (os.path.join(os.environ.get('USERPROFILE', ''), 'AppData\\Local\\Microsoft\\Windows\\WER'), "Error Reports")
        ]

    def cleanup_temp_files(self) -> CleanupResult:
        """Clean all temporary files"""
        start_time = time.time()
        files_deleted = 0
        space_freed = 0
        errors = []
        
        self.logger.info("Starting temporary files cleanup...")
        
        for temp_dir in self.temp_directories:
            if not temp_dir or not os.path.exists(temp_dir):
                continue
                
            try:
                # Get size before cleanup
                dir_size_before = self._get_directory_size(temp_dir)
                files_before = self._count_files_in_directory(temp_dir)
                
                # Clean the directory
                cleaned_files, cleaned_size = self._clean_directory_safe(temp_dir)
                
                files_deleted += cleaned_files
                space_freed += cleaned_size
                
                self.logger.info(f"Cleaned {temp_dir}: {cleaned_files} files, {cleaned_size/1024/1024:.1f} MB")
                
            except Exception as e:
                error_msg = f"Error cleaning temp directory {temp_dir}: {e}"
                errors.append(error_msg)
                self.logger.error(error_msg)
        
        return CleanupResult(
            category="Temporary Files",
            files_deleted=files_deleted,
            space_freed_mb=space_freed / (1024 * 1024),
            success=len(errors) == 0,
            errors=errors,
            duration_seconds=round(time.time() - start_time, 2)
        )

    def cleanup_screenshots(self, older_than_days: int = 30) -> CleanupResult:
        """Clean screenshot files older than specified days"""
        start_time = time.time()
        files_deleted = 0
        space_freed = 0
        errors = []
        
        self.logger.info(f"Starting screenshot cleanup (older than {older_than_days} days)...")
        
        cutoff_time = time.time() - (older_than_days * 24 * 3600)
        
        for screenshot_dir in self.screenshot_directories:
            if not os.path.exists(screenshot_dir):
                continue
                
            try:
                for pattern in self.screenshot_patterns:
                    pattern_path = os.path.join(screenshot_dir, pattern)
                    
                    for file_path in glob.glob(pattern_path, recursive=False):
                        try:
                            if os.path.isfile(file_path):
                                file_stat = os.stat(file_path)
                                
                                # Check if file is older than cutoff
                                if file_stat.st_mtime < cutoff_time:
                                    file_size = file_stat.st_size
                                    os.remove(file_path)
                                    files_deleted += 1
                                    space_freed += file_size
                                    
                                    self.logger.debug(f"Deleted screenshot: {file_path}")
                                    
                        except Exception as e:
                            error_msg = f"Error deleting screenshot {file_path}: {e}"
                            errors.append(error_msg)
                            self.logger.warning(error_msg)
                            
            except Exception as e:
                error_msg = f"Error scanning directory {screenshot_dir}: {e}"
                errors.append(error_msg)
                self.logger.error(error_msg)
        
        self.logger.info(f"Screenshot cleanup completed: {files_deleted} files, {space_freed/1024/1024:.1f} MB")
        
        return CleanupResult(
            category="Screenshots",
            files_deleted=files_deleted,
            space_freed_mb=space_freed / (1024 * 1024),
            success=len(errors) == 0,
            errors=errors,
            duration_seconds=round(time.time() - start_time, 2)
        )

    def empty_recycle_bin(self) -> CleanupResult:
        """Empty the Windows Recycle Bin"""
        start_time = time.time()
        files_deleted = 0
        space_freed = 0
        errors = []
        
        self.logger.info("Starting Recycle Bin cleanup...")
        
        try:
            # Method 1: PowerShell command (most reliable)
            try:
                # Get recycle bin size before cleanup
                recycle_size = self._get_recycle_bin_size()
                
                # Empty recycle bin using PowerShell
                result = subprocess.run([
                    'powershell', '-Command',
                    'Clear-RecycleBin -Force'
                ], capture_output=True, text=True, timeout=60)
                
                if result.returncode == 0:
                    files_deleted = 1  # Symbolic - we don't know exact count
                    space_freed = recycle_size
                    self.logger.info(f"Recycle Bin emptied successfully: {space_freed/1024/1024:.1f} MB freed")
                else:
                    raise Exception(f"PowerShell command failed: {result.stderr}")
                    
            except subprocess.TimeoutExpired:
                errors.append("Recycle Bin cleanup timed out")
            except Exception as ps_error:
                # Method 2: Direct file deletion (fallback)
                self.logger.warning(f"PowerShell method failed: {ps_error}, trying direct deletion")
                
                recycle_dirs = []
                # Find recycle bin directories for all drives
                for drive in psutil.disk_partitions():
                    if 'fixed' in drive.opts:
                        recycle_dir = os.path.join(drive.mountpoint, '$Recycle.Bin')
                        if os.path.exists(recycle_dir):
                            recycle_dirs.append(recycle_dir)
                
                for recycle_dir in recycle_dirs:
                    try:
                        deleted_files, freed_space = self._clean_directory_safe(recycle_dir)
                        files_deleted += deleted_files
                        space_freed += freed_space
                    except Exception as e:
                        errors.append(f"Error cleaning recycle bin {recycle_dir}: {e}")
                        
        except Exception as e:
            error_msg = f"Recycle Bin cleanup failed: {e}"
            errors.append(error_msg)
            self.logger.error(error_msg)
        
        return CleanupResult(
            category="Recycle Bin",
            files_deleted=files_deleted,
            space_freed_mb=space_freed / (1024 * 1024),
            success=len(errors) == 0,
            errors=errors,
            duration_seconds=round(time.time() - start_time, 2)
        )

    def cleanup_browser_cache(self) -> CleanupResult:
        """Clean browser caches"""
        start_time = time.time()
        files_deleted = 0
        space_freed = 0
        errors = []
        
        self.logger.info("Starting browser cache cleanup...")
        
        for cache_path, browser_name in self.browser_caches:
            if not os.path.exists(cache_path):
                continue
                
            try:
                if browser_name == "Firefox Cache":
                    # Firefox has multiple profile directories
                    if os.path.isdir(cache_path):
                        for profile in os.listdir(cache_path):
                            profile_cache = os.path.join(cache_path, profile, 'cache2')
                            if os.path.exists(profile_cache):
                                deleted_files, freed_space = self._clean_directory_safe(profile_cache)
                                files_deleted += deleted_files
                                space_freed += freed_space
                else:
                    # Other browsers
                    deleted_files, freed_space = self._clean_directory_safe(cache_path)
                    files_deleted += deleted_files
                    space_freed += freed_space
                
                self.logger.info(f"Cleaned {browser_name}: {freed_space/1024/1024:.1f} MB")
                
            except Exception as e:
                error_msg = f"Error cleaning {browser_name}: {e}"
                errors.append(error_msg)
                self.logger.error(error_msg)
        
        return CleanupResult(
            category="Browser Cache",
            files_deleted=files_deleted,
            space_freed_mb=space_freed / (1024 * 1024),
            success=len(errors) == 0,
            errors=errors,
            duration_seconds=round(time.time() - start_time, 2)
        )

    def cleanup_system_files(self) -> CleanupResult:
        """Clean Windows system temporary files"""
        start_time = time.time()
        files_deleted = 0
        space_freed = 0
        errors = []
        
        self.logger.info("Starting system files cleanup...")
        
        for system_path, category_name in self.system_cleanup_paths:
            if not os.path.exists(system_path):
                continue
                
            try:
                deleted_files, freed_space = self._clean_directory_safe(system_path)
                files_deleted += deleted_files
                space_freed += freed_space
                
                self.logger.info(f"Cleaned {category_name}: {deleted_files} files, {freed_space/1024/1024:.1f} MB")
                
            except Exception as e:
                error_msg = f"Error cleaning {category_name}: {e}"
                errors.append(error_msg)
                self.logger.error(error_msg)
        
        return CleanupResult(
            category="System Files",
            files_deleted=files_deleted,
            space_freed_mb=space_freed / (1024 * 1024),
            success=len(errors) == 0,
            errors=errors,
            duration_seconds=round(time.time() - start_time, 2)
        )

    def run_comprehensive_cleanup(self, include_screenshots: bool = True, 
                                screenshot_days: int = 30) -> Dict[str, CleanupResult]:
        """Run complete disk cleanup"""
        self.logger.info("Starting comprehensive disk cleanup...")
        
        results = {}
        
        # 1. Clean temporary files
        results['temp_files'] = self.cleanup_temp_files()
        
        # 2. Clean screenshots (optional)
        if include_screenshots:
            results['screenshots'] = self.cleanup_screenshots(screenshot_days)
        
        # 3. Empty recycle bin
        results['recycle_bin'] = self.empty_recycle_bin()
        
        # 4. Clean browser caches
        results['browser_cache'] = self.cleanup_browser_cache()
        
        # 5. Clean system files
        results['system_files'] = self.cleanup_system_files()
        
        # Calculate totals
        total_files = sum(r.files_deleted for r in results.values())
        total_space = sum(r.space_freed_mb for r in results.values())
        total_errors = sum(len(r.errors) for r in results.values())
        
        self.logger.info(f" Disk cleanup completed!")
        self.logger.info(f"   Files deleted: {total_files}")
        self.logger.info(f"   Space freed: {total_space:.1f} MB")
        self.logger.info(f"    Errors: {total_errors}")
        
        return results

    def _clean_directory_safe(self, directory_path: str) -> Tuple[int, int]:
        """Safely clean a directory and return (files_deleted, bytes_freed)"""
        files_deleted = 0
        bytes_freed = 0
        
        if not os.path.exists(directory_path):
            return files_deleted, bytes_freed
        
        try:
            for root, dirs, files in os.walk(directory_path, topdown=False):
                # Delete files
                for file in files:
                    try:
                        file_path = os.path.join(root, file)
                        file_size = os.path.getsize(file_path)
                        os.remove(file_path)
                        files_deleted += 1
                        bytes_freed += file_size
                    except (PermissionError, FileNotFoundError, OSError):
                        # Skip files that can't be deleted (in use, no permission, etc.)
                        continue
                
                # Delete empty directories
                for dir_name in dirs:
                    try:
                        dir_path = os.path.join(root, dir_name)
                        if not os.listdir(dir_path):  # Only delete if empty
                            os.rmdir(dir_path)
                    except (PermissionError, OSError):
                        # Skip directories that can't be deleted
                        continue
                        
        except Exception as e:
            self.logger.warning(f"Error walking directory {directory_path}: {e}")
        
        return files_deleted, bytes_freed

    def _get_directory_size(self, directory_path: str) -> int:
        """Get total size of directory in bytes"""
        total_size = 0
        try:
            for dirpath, dirnames, filenames in os.walk(directory_path):
                for filename in filenames:
                    try:
                        file_path = os.path.join(dirpath, filename)
                        total_size += os.path.getsize(file_path)
                    except (OSError, FileNotFoundError):
                        continue
        except Exception:
            pass
        return total_size

    def _count_files_in_directory(self, directory_path: str) -> int:
        """Count total files in directory"""
        file_count = 0
        try:
            for dirpath, dirnames, filenames in os.walk(directory_path):
                file_count += len(filenames)
        except Exception:
            pass
        return file_count

    def _get_recycle_bin_size(self) -> int:
        """Get current recycle bin size in bytes"""
        total_size = 0
        try:
            # Use PowerShell to get recycle bin size
            result = subprocess.run([
                'powershell', '-Command',
                '(Get-ChildItem -Path "C:\\$Recycle.Bin" -Recurse -Force | Measure-Object -Property Length -Sum).Sum'
            ], capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0 and result.stdout.strip().isdigit():
                total_size = int(result.stdout.strip())
        except Exception:
            # Fallback to manual calculation
            for drive in psutil.disk_partitions():
                if 'fixed' in drive.opts:
                    recycle_dir = os.path.join(drive.mountpoint, '$Recycle.Bin')
                    if os.path.exists(recycle_dir):
                        total_size += self._get_directory_size(recycle_dir)
        
        return total_size


# Example usage and testing
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    cleanup = DiskCleanup()
    
    print(" DISK CLEANUP UTILITY")
    print("=" * 50)
    
    # Run comprehensive cleanup
    results = cleanup.run_comprehensive_cleanup(
        include_screenshots=True, 
        screenshot_days=30
    )
    
    # Display results
    print("\n CLEANUP RESULTS:")
    print("=" * 30)
    
    total_files = 0
    total_space = 0.0
    
    for category, result in results.items():
        status = "" if result.success else ""
        print(f"{status} {result.category}:")
        print(f"    Files: {result.files_deleted}")
        print(f"    Space: {result.space_freed_mb:.1f} MB")
        print(f"     Time: {result.duration_seconds}s")
        if result.errors:
            print(f"     Errors: {len(result.errors)}")
        print()
        
        total_files += result.files_deleted
        total_space += result.space_freed_mb
    
    print(" TOTAL CLEANUP RESULTS:")
    print(f"    Total files deleted: {total_files}")
    print(f"    Total space freed: {total_space:.1f} MB ({total_space/1024:.2f} GB)")
