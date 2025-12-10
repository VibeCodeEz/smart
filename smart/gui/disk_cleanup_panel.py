#!/usr/bin/env python3
"""
Disk Cleanup GUI Panel
Interactive disk cleanup interface with advanced options
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import logging
from typing import Dict, Callable, Optional

# Import optimization modules
try:
    from performance_optimizer.disk_cleanup import DiskCleanup
    from performance_optimizer.one_click_optimizer import OneClickOptimizer
except ImportError:
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from performance_optimizer.disk_cleanup import DiskCleanup
    from performance_optimizer.one_click_optimizer import OneClickOptimizer

class DiskCleanupPanel:
    def __init__(self, parent_frame: tk.Frame, logger: logging.Logger = None):
        self.parent_frame = parent_frame
        self.logger = logger or logging.getLogger('DiskCleanupPanel')
        
        # Initialize cleanup modules
        self.disk_cleanup = DiskCleanup(logger)
        self.optimizer = OneClickOptimizer(logger)
        
        # Cleanup options
        self.cleanup_options = {
            'temp_files': tk.BooleanVar(value=True),
            'screenshots': tk.BooleanVar(value=True),
            'recycle_bin': tk.BooleanVar(value=True),
            'browser_cache': tk.BooleanVar(value=True),
            'system_files': tk.BooleanVar(value=True)
        }
        
        # Screenshot cleanup settings
        self.screenshot_days = tk.IntVar(value=30)
        
        # Progress tracking
        self.cleanup_progress = tk.DoubleVar(value=0)
        self.cleanup_status = tk.StringVar(value="Ready to clean...")
        self.is_cleaning = False
        
        # Results tracking
        self.last_cleanup_results = None
        
        # Create the GUI
        self.create_widgets()
        
    def create_widgets(self):
        """Create the disk cleanup interface"""
        # Main container with padding
        main_container = ttk.Frame(self.parent_frame, padding="10")
        main_container.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        title_label = ttk.Label(main_container, text=" Disk Cleanup", 
                               font=('Arial', 14, 'bold'))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 15), sticky=tk.W)
        
        # Cleanup options frame
        options_frame = ttk.LabelFrame(main_container, text="Cleanup Options", padding="10")
        options_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Cleanup checkboxes
        cleanup_descriptions = {
            'temp_files': ' Temporary Files (Windows temp, app temp files)',
            'browser_cache': ' Browser Caches (Chrome, Firefox, Edge)',
            'system_files': ' System Files (Update cache, prefetch, error reports)',
            'screenshots': ' Screenshots (older than specified days)',
            'recycle_bin': ' Empty Recycle Bin (permanently delete all items)'
        }
        
        row = 0
        for option, description in cleanup_descriptions.items():
            cb = ttk.Checkbutton(options_frame, text=description, 
                                variable=self.cleanup_options[option])
            cb.grid(row=row, column=0, sticky=tk.W, pady=2)
            row += 1
        
        # Screenshot days setting
        screenshot_frame = ttk.Frame(options_frame)
        screenshot_frame.grid(row=3, column=1, sticky=(tk.W, tk.E), padx=(20, 0))
        
        ttk.Label(screenshot_frame, text="Delete screenshots older than:").grid(row=0, column=0, sticky=tk.W)
        
        days_frame = ttk.Frame(screenshot_frame)
        days_frame.grid(row=1, column=0, sticky=tk.W, pady=2)
        
        ttk.Spinbox(days_frame, from_=1, to=365, width=5, 
                   textvariable=self.screenshot_days).grid(row=0, column=0)
        ttk.Label(days_frame, text="days").grid(row=0, column=1, padx=(5, 0))
        
        # Action buttons frame
        buttons_frame = ttk.Frame(main_container)
        buttons_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Quick cleanup button
        self.quick_btn = ttk.Button(buttons_frame, text=" Quick Cleanup", 
                                   command=self.run_quick_cleanup,
                                   style="Accent.TButton")
        self.quick_btn.grid(row=0, column=0, padx=(0, 10))
        
        # Custom cleanup button
        self.custom_btn = ttk.Button(buttons_frame, text=" Custom Cleanup", 
                                    command=self.run_custom_cleanup)
        self.custom_btn.grid(row=0, column=1, padx=(0, 10))
        
        # Analyze only button
        self.analyze_btn = ttk.Button(buttons_frame, text=" Analyze Only", 
                                     command=self.analyze_disk_space)
        self.analyze_btn.grid(row=0, column=2)
        
        # Progress frame
        progress_frame = ttk.LabelFrame(main_container, text="Progress", padding="10")
        progress_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Status label
        self.status_label = ttk.Label(progress_frame, textvariable=self.cleanup_status)
        self.status_label.grid(row=0, column=0, sticky=tk.W)
        
        # Progress bar
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.cleanup_progress,
                                           maximum=100, length=400)
        self.progress_bar.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        
        # Results frame
        results_frame = ttk.LabelFrame(main_container, text="Results", padding="10")
        results_frame.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Results text widget with scrollbar
        results_container = ttk.Frame(results_frame)
        results_container.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.results_text = tk.Text(results_container, height=8, width=70, wrap=tk.WORD,
                                   font=('Consolas', 9))
        results_scrollbar = ttk.Scrollbar(results_container, orient=tk.VERTICAL, 
                                         command=self.results_text.yview)
        self.results_text.configure(yscrollcommand=results_scrollbar.set)
        
        self.results_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        results_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        # Configure grid weights
        main_container.columnconfigure(1, weight=1)
        results_container.columnconfigure(0, weight=1)
        results_container.rowconfigure(0, weight=1)
        
        # Initial display
        self.display_initial_info()
        
    def display_initial_info(self):
        """Display initial disk space information"""
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(tk.END, " DISK CLEANUP READY\n")
        self.results_text.insert(tk.END, "=" * 50 + "\n\n")
        
        try:
            import psutil
            
            # Get disk usage for all drives
            self.results_text.insert(tk.END, " Current Disk Usage:\n")
            for partition in psutil.disk_partitions():
                if 'fixed' in partition.opts:
                    try:
                        usage = psutil.disk_usage(partition.mountpoint)
                        total_gb = usage.total / (1024**3)
                        used_gb = usage.used / (1024**3)
                        free_gb = usage.free / (1024**3)
                        percent = (usage.used / usage.total) * 100
                        
                        self.results_text.insert(tk.END, 
                            f"  Drive {partition.device}: {used_gb:.1f} GB / {total_gb:.1f} GB "
                            f"({percent:.1f}% used, {free_gb:.1f} GB free)\n")
                    except:
                        continue
                        
            self.results_text.insert(tk.END, "\n Cleanup Options:\n")
            self.results_text.insert(tk.END, "   Quick Cleanup: Fast cleanup of temp files and caches\n")
            self.results_text.insert(tk.END, "   Custom Cleanup: Choose specific items to clean\n")
            self.results_text.insert(tk.END, "   Analyze Only: See what would be cleaned without deleting\n")
            
        except Exception as e:
            self.results_text.insert(tk.END, f"Error getting disk info: {e}\n")
    
    def run_quick_cleanup(self):
        """Run quick cleanup with default settings"""
        if self.is_cleaning:
            return
            
        # Confirm action
        if not messagebox.askyesno("Quick Cleanup", 
                                  "This will clean temporary files, browser caches, and empty recycle bin.\n\n"
                                  "Are you sure you want to continue?"):
            return
            
        self.is_cleaning = True
        self.quick_btn.configure(state='disabled')
        self.custom_btn.configure(state='disabled')
        self.analyze_btn.configure(state='disabled')
        
        # Run in background thread
        threading.Thread(target=self._run_quick_cleanup_worker, daemon=True).start()
    
    def run_custom_cleanup(self):
        """Run cleanup with custom settings"""
        if self.is_cleaning:
            return
            
        # Check if any options are selected
        selected_options = [name for name, var in self.cleanup_options.items() if var.get()]
        if not selected_options:
            messagebox.showwarning("No Options Selected", "Please select at least one cleanup option.")
            return
            
        # Build confirmation message
        confirm_msg = "The following cleanup operations will be performed:\n\n"
        for option in selected_options:
            if option == 'temp_files':
                confirm_msg += " Clean temporary files\n"
            elif option == 'browser_cache':
                confirm_msg += " Clear browser caches\n"
            elif option == 'system_files':
                confirm_msg += " Clean system files\n"
            elif option == 'screenshots':
                days = self.screenshot_days.get()
                confirm_msg += f" Delete screenshots older than {days} days\n"
            elif option == 'recycle_bin':
                confirm_msg += " Empty recycle bin (PERMANENT deletion)\n"
        
        confirm_msg += "\nAre you sure you want to continue?"
        
        if not messagebox.askyesno("Custom Cleanup", confirm_msg):
            return
            
        self.is_cleaning = True
        self.quick_btn.configure(state='disabled')
        self.custom_btn.configure(state='disabled')
        self.analyze_btn.configure(state='disabled')
        
        # Run in background thread
        threading.Thread(target=self._run_custom_cleanup_worker, daemon=True).start()
    
    def analyze_disk_space(self):
        """Analyze what would be cleaned without actually cleaning"""
        if self.is_cleaning:
            return
            
        self.is_cleaning = True
        self.quick_btn.configure(state='disabled')
        self.custom_btn.configure(state='disabled')
        self.analyze_btn.configure(state='disabled')
        
        # Run analysis in background
        threading.Thread(target=self._analyze_disk_space_worker, daemon=True).start()
    
    def _run_quick_cleanup_worker(self):
        """Worker thread for quick cleanup"""
        try:
            self._update_status("Starting quick cleanup...", 0)
            
            # Use the comprehensive disk cleanup
            results = self.optimizer.run_comprehensive_disk_cleanup(
                include_screenshots=False,  # Quick mode doesn't clean screenshots
                screenshot_days=30,
                empty_recycle_bin=True
            )
            
            self._update_status("Cleanup complete!", 100)
            self.parent_frame.after(0, lambda: self._display_cleanup_results(results))
            
        except Exception as e:
            self.logger.error(f"Quick cleanup failed: {e}")
            self._update_status(f"Cleanup failed: {e}", 0)
        finally:
            self.parent_frame.after(0, self._cleanup_finished)
    
    def _run_custom_cleanup_worker(self):
        """Worker thread for custom cleanup"""
        try:
            self._update_status("Starting custom cleanup...", 0)
            
            selected_options = {name: var.get() for name, var in self.cleanup_options.items()}
            
            if selected_options['screenshots']:
                results = self.optimizer.run_comprehensive_disk_cleanup(
                    include_screenshots=True,
                    screenshot_days=self.screenshot_days.get(),
                    empty_recycle_bin=selected_options['recycle_bin']
                )
            else:
                results = self.optimizer.run_comprehensive_disk_cleanup(
                    include_screenshots=False,
                    screenshot_days=30,
                    empty_recycle_bin=selected_options['recycle_bin']
                )
            
            # Filter results based on selected options
            if 'detailed_results' in results:
                filtered_results = {}
                for category, result in results['detailed_results'].items():
                    if category == 'temp_files' and selected_options['temp_files']:
                        filtered_results[category] = result
                    elif category == 'browser_cache' and selected_options['browser_cache']:
                        filtered_results[category] = result
                    elif category == 'system_files' and selected_options['system_files']:
                        filtered_results[category] = result
                    elif category == 'screenshots' and selected_options['screenshots']:
                        filtered_results[category] = result
                    elif category == 'recycle_bin' and selected_options['recycle_bin']:
                        filtered_results[category] = result
                
                results['detailed_results'] = filtered_results
            
            self._update_status("Custom cleanup complete!", 100)
            self.parent_frame.after(0, lambda: self._display_cleanup_results(results))
            
        except Exception as e:
            self.logger.error(f"Custom cleanup failed: {e}")
            self._update_status(f"Cleanup failed: {e}", 0)
        finally:
            self.parent_frame.after(0, self._cleanup_finished)
    
    def _analyze_disk_space_worker(self):
        """Worker thread for disk space analysis"""
        try:
            self._update_status("Analyzing disk space...", 20)
            
            # Get temp file sizes without deleting
            temp_analysis = self._analyze_category("temp_files")
            self._update_status("Analyzing browser caches...", 40)
            
            browser_analysis = self._analyze_category("browser_cache")
            self._update_status("Analyzing system files...", 60)
            
            system_analysis = self._analyze_category("system_files")
            self._update_status("Analyzing screenshots...", 80)
            
            screenshot_analysis = self._analyze_category("screenshots")
            self._update_status("Analyzing recycle bin...", 90)
            
            recycle_analysis = self._analyze_category("recycle_bin")
            
            # Compile results
            analysis_results = {
                'temp_files': temp_analysis,
                'browser_cache': browser_analysis,
                'system_files': system_analysis,
                'screenshots': screenshot_analysis,
                'recycle_bin': recycle_analysis
            }
            
            self._update_status("Analysis complete!", 100)
            self.parent_frame.after(0, lambda: self._display_analysis_results(analysis_results))
            
        except Exception as e:
            self.logger.error(f"Disk analysis failed: {e}")
            self._update_status(f"Analysis failed: {e}", 0)
        finally:
            self.parent_frame.after(0, self._cleanup_finished)
    
    def _analyze_category(self, category: str) -> Dict:
        """Analyze a specific cleanup category without deleting"""
        # This is a simplified analysis - in a full implementation,
        # you'd scan directories and calculate sizes without deleting
        import os
        import glob
        
        analysis = {'files_count': 0, 'estimated_size_mb': 0.0}
        
        try:
            if category == 'temp_files':
                temp_dirs = [
                    os.environ.get('TEMP', ''),
                    os.environ.get('TMP', ''),
                    os.path.join(os.environ.get('WINDIR', ''), 'Temp'),
                ]
                
                for temp_dir in temp_dirs:
                    if os.path.exists(temp_dir):
                        for root, dirs, files in os.walk(temp_dir):
                            for file in files:
                                try:
                                    file_path = os.path.join(root, file)
                                    size = os.path.getsize(file_path)
                                    analysis['files_count'] += 1
                                    analysis['estimated_size_mb'] += size / (1024 * 1024)
                                except:
                                    continue
                                    
            elif category == 'recycle_bin':
                # Estimate recycle bin size
                import psutil
                for drive in psutil.disk_partitions():
                    if 'fixed' in drive.opts:
                        recycle_dir = os.path.join(drive.mountpoint, '$Recycle.Bin')
                        if os.path.exists(recycle_dir):
                            for root, dirs, files in os.walk(recycle_dir):
                                for file in files:
                                    try:
                                        file_path = os.path.join(root, file)
                                        size = os.path.getsize(file_path)
                                        analysis['files_count'] += 1
                                        analysis['estimated_size_mb'] += size / (1024 * 1024)
                                    except:
                                        continue
                                        
            # Add more category analysis as needed
            
        except Exception as e:
            self.logger.warning(f"Analysis error for {category}: {e}")
            
        return analysis
    
    def _update_status(self, status: str, progress: float):
        """Update status and progress from worker thread"""
        self.parent_frame.after(0, lambda: self.cleanup_status.set(status))
        self.parent_frame.after(0, lambda: self.cleanup_progress.set(progress))
    
    def _display_cleanup_results(self, results: Dict):
        """Display cleanup results in the text widget"""
        self.last_cleanup_results = results
        
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(tk.END, " DISK CLEANUP COMPLETED\n")
        self.results_text.insert(tk.END, "=" * 50 + "\n\n")
        
        # Summary
        self.results_text.insert(tk.END, " CLEANUP SUMMARY:\n")
        self.results_text.insert(tk.END, f"    Files deleted: {results.get('files_deleted', 0):,}\n")
        self.results_text.insert(tk.END, f"   Space freed: {results.get('space_freed_mb', 0):.1f} MB ({results.get('space_freed_gb', 0):.2f} GB)\n")
        self.results_text.insert(tk.END, f"   Categories cleaned: {results.get('categories_cleaned', 0)}\n")
        self.results_text.insert(tk.END, f"    Duration: {results.get('total_duration', 0):.1f} seconds\n")
        self.results_text.insert(tk.END, f"   Errors: {results.get('errors', 0)}\n\n")
        
        # Detailed results
        if 'detailed_results' in results:
            self.results_text.insert(tk.END, " DETAILED RESULTS:\n")
            for category, result in results['detailed_results'].items():
                status_icon = "" if result.success else ""
                self.results_text.insert(tk.END, f"{status_icon} {result.category}:\n")
                self.results_text.insert(tk.END, f"   Files: {result.files_deleted:,}\n")
                self.results_text.insert(tk.END, f"   Space: {result.space_freed_mb:.1f} MB\n")
                self.results_text.insert(tk.END, f"   Time: {result.duration_seconds:.1f}s\n")
                if result.errors:
                    self.results_text.insert(tk.END, f"   Errors: {len(result.errors)}\n")
                self.results_text.insert(tk.END, "\n")
        
        # Success message
        if results.get('success', False):
            self.results_text.insert(tk.END, " Cleanup completed successfully!\n")
        else:
            self.results_text.insert(tk.END, " Cleanup completed with some errors. Check logs for details.\n")
    
    def _display_analysis_results(self, results: Dict):
        """Display analysis results"""
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(tk.END, " DISK SPACE ANALYSIS\n")
        self.results_text.insert(tk.END, "=" * 50 + "\n\n")
        
        total_files = 0
        total_size_mb = 0.0
        
        for category, analysis in results.items():
            if analysis['files_count'] > 0 or analysis['estimated_size_mb'] > 0:
                self.results_text.insert(tk.END, f" {category.replace('_', ' ').title()}:\n")
                self.results_text.insert(tk.END, f"   Files: {analysis['files_count']:,}\n")
                self.results_text.insert(tk.END, f"   Size: {analysis['estimated_size_mb']:.1f} MB\n\n")
                
                total_files += analysis['files_count']
                total_size_mb += analysis['estimated_size_mb']
        
        self.results_text.insert(tk.END, f" TOTAL POTENTIAL CLEANUP:\n")
        self.results_text.insert(tk.END, f"   Files: {total_files:,}\n")
        self.results_text.insert(tk.END, f"   Space: {total_size_mb:.1f} MB ({total_size_mb/1024:.2f} GB)\n\n")
        
        self.results_text.insert(tk.END, " Use 'Custom Cleanup' to clean selected items.\n")
    
    def _cleanup_finished(self):
        """Re-enable buttons after cleanup"""
        self.is_cleaning = False
        self.quick_btn.configure(state='normal')
        self.custom_btn.configure(state='normal')
        self.analyze_btn.configure(state='normal')
        self.cleanup_status.set("Ready to clean...")
        self.cleanup_progress.set(0)


# Example usage for standalone testing
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    root = tk.Tk()
    root.title("Disk Cleanup Panel Test")
    root.geometry("800x700")
    
    main_frame = ttk.Frame(root)
    main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    cleanup_panel = DiskCleanupPanel(main_frame)
    
    root.mainloop()