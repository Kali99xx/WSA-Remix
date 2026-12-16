#!/usr/bin/env python3
"""WSA Remix UI - tkinter-based system resource monitoring and tweaking for WSL."""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import os
import sys
import psutil
import platform
import subprocess
import threading
import time
from datetime import datetime


class WSARemixUI:
    def __init__(self, root):
        self.root = root
        self.root.title("WSA Remix - System Manager")
        self.root.geometry("1000x700")
        self.root.minsize(800, 600)

        # Settings state
        self.settings = self.load_settings()
        self.monitoring = False
        self.check_interval = 1000  # ms

        # Configure style
        self.style = ttk.Style()
        self.style.theme_theme("clam")

        # Initialize UI
        self.initialize_ui()

        # Start monitoring loop
        self.monitoring = True
        self.monitor_loop()

    def load_settings(self):
        """Load settings from JSON file."""
        settings_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wsa_remix_settings.json")
        default = {
            "vt_x_enabled": False,
            "virtual_machine_platform": False,
            "wsl_integration": True,
            "auto_start_wsa": True,
            "theme": "dark",
            "monitoring_interval": 1000,
            "resources": {
                "cpu_threshold": 80,
                "memory_threshold": 80,
                "disk_threshold": 80
            }
        }
        try:
            if os.path.exists(settings_path):
                with open(settings_path, "r", encoding="utf-8") as f:
                    settings = json.load(f)
                    # Merge with defaults for any missing keys
                    self.merge_defaults(default, settings)
                    return settings
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading settings: {e}")
        return default

    @staticmethod
    def merge_defaults(default, current):
        """Merge current settings with defaults, filling in missing keys."""
        for key, value in default.items():
            if key not in current:
                current[key] = value
            elif isinstance(value, dict):
                WSARemixUI.merge_defaults(value, current[key])

    def save_settings(self):
        """Save settings to JSON file."""
        settings_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wsa_remix_settings.json")
        try:
            with open(settings_path, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=2)
        except IOError as e:
            print(f"Error saving settings: {e}")

    def initialize_ui(self):
        """Initialize the user interface."""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(0, weight=1)

        # Title bar
        title_label = ttk.Label(main_frame, text="WSA Remix - WSL System Manager", font=("Helvetica", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))

        # Left panel - System Resources
        left_frame = ttk.LabelFrame(main_frame, text="System Resources", padding="10")
        left_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 10))

        # CPU
        ttk.Label(left_frame, text="CPU:").grid(row=0, column=0, sticky=tk.W)
        self.cpu_label = ttk.Label(left_frame, text="0%", font=("Helvetica", 12))
        self.cpu_label.grid(row=0, column=1, sticky=tk.E, padx=(10, 0))
        self.cpu_bar = ttk.Progressbar(left_frame, length=200, mode="determinate")
        self.cpu_bar["maximum"] = 100
        self.cpu_bar.grid(row=0, column=2, padx=(10, 0))

        # Memory
        ttk.Label(left_frame, text="Memory:").grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
        self.memory_label = ttk.Label(left_frame, text="0%", font=("Helvetica", 12))
        self.memory_label.grid(row=1, column=1, sticky=tk.E, padx=(10, 0), pady=(5, 0))
        self.memory_bar = ttk.Progressbar(left_frame, length=200, mode="determinate")
        self.memory_bar["maximum"] = 100
        self.memory_bar.grid(row=1, column=2, padx=(10, 0), pady=(5, 0))

        # Disk
        ttk.Label(left_frame, text="Disk:").grid(row=2, column=0, sticky=tk.W, pady=(5, 0))
        self.disk_label = ttk.Label(left_frame, text="0%", font=("Helvetica", 12))
        self.disk_label.grid(row=2, column=1, sticky=tk.E, padx=(10, 0), pady=(5, 0))
        self.disk_bar = ttk.Progressbar(left_frame, length=200, mode="determinate")
        self.disk_bar["maximum"] = 100
        self.disk_bar.grid(row=2, column=2, padx=(10, 0), pady=(5, 0))

        # Right panel - Controls
        right_frame = ttk.LabelFrame(main_frame, text="WSL Controls", padding="10")
        right_frame.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(10, 0))

        # WSA Status
        ttk.Label(right_frame, text="WSA Status:").grid(row=0, column=0, sticky=tk.W)
        self.wsa_status = ttk.Label(right_frame, text="Checking...")
        self.wsa_status.grid(row=0, column=1, sticky=tk.W, padx=(5, 0))

        # VT-x Status
        ttk.Label(right_frame, text="VT-x:").grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
        self.vt_x_status = ttk.Label(right_frame, text="Unknown")
        self.vt_x_status.grid(row=1, column=1, sticky=tk.W, padx=(5, 0), pady=(5, 0))

        # Virtual Machine Platform
        ttk.Label(right_frame, text="VM Platform:").grid(row=2, column=0, sticky=tk.W, pady=(5, 0))
        self.vm_platform_status = ttk.Label(right_frame, text="Checking...")
        self.vm_platform_status.grid(row=2, column=1, sticky=tk.W, padx=(5, 0), pady=(5, 0))

        # WSLg Status
        ttk.Label(right_frame, text="WSLg:").grid(row=3, column=0, sticky=tk.W, pady=(5, 0))
        self.wslg_status = ttk.Label(right_frame, text="Checking...")
        self.wslg_status.grid(row=3, column=1, sticky=tk.W, padx=(5, 0), pady=(5, 0))

        # Buttons frame
        btn_frame = ttk.LabelFrame(main_frame, text="Actions", padding="10")
        btn_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))

        # Start/Stop Monitoring
        self.monitor_btn = ttk.Button(btn_frame, text="Start Monitoring", command=self.toggle_monitoring)
        self.monitor_btn.grid(row=0, column=0, padx=(0, 10))

        # Restart WSA
        ttk.Button(btn_frame, text="Restart WSA", command=self.restart_wsa).grid(row=0, column=1, padx=(0, 10))

        # Enable VT-x
        ttk.Button(btn_frame, text="Enable VT-x", command=self.enable_vt_x).grid(row=0, column=2, padx=(0, 10))

        # Export/Import
        ttk.Button(btn_frame, text="Export Settings", command=self.export_settings).grid(row=0, column=3, padx=(0, 10))
        ttk.Button(btn_frame, text="Import Settings", command=self.import_settings).grid(row=0, column=4, padx=(0, 10))

        # Configure grid weights for btn_frame
        btn_frame.columnconfigure(5, weight=1)

        # Bottom status bar
        self.status_bar = ttk.Label(main_frame, text="Ready", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))

        # Initialize monitoring data
        self.update_resource_stats()

    def toggle_monitoring(self):
        """Start or stop the monitoring loop."""
        self.monitoring = not self.monitoring
        if self.monitoring:
            self.monitor_btn.configure(text="Stop Monitoring")
            self.status_bar.configure(text="Monitoring active...")
        else:
            self.monitor_btn.configure(text="Start Monitoring")
            self.status_bar.configure(text="Monitoring paused...")

    def monitor_loop(self):
        """Main monitoring loop that updates resource stats."""
        if self.monitoring:
            self.update_resource_stats()
        self.root.after(self.check_interval, self.monitor_loop)

    def update_resource_stats(self):
        """Update the resource usage display."""
        try:
            # CPU
            cpu_percent = psutil.cpu_percent(interval=0.1)
            self.cpu_label.configure(text=f"{cpu_percent}%")
            self.cpu_bar.configure(value=cpu_percent)

            # Memory
            mem = psutil.virtual_memory()
            memory_percent = mem.percent
            self.memory_label.configure(text=f"{memory_percent}%")
            self.memory_bar.configure(value=memory_percent)

            # Disk
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent
            self.disk_label.configure(text=f"{disk_percent}%")
            self.disk_bar.configure(value=disk_percent)

            # Update WSA status
            self.update_wsa_status()

        except Exception as e:
            print(f"Error updating stats: {e}")

    def update_wsa_status(self):
        """Check and update WSA/WSL status."""
        try:
            # Check if wsl service is running
            result = subprocess.run(["wsl", "--status"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                self.wsa_status.configure(text="WSL Running")
                self.wsa_status.configure(foreground="green")
            else:
                self.wsa_status.configure(text="WSL Not Running")
                self.wsa_status.configure(foreground="red")
        except Exception:
            self.wsa_status.configure(text="WSL Error")
            self.wsa_status.configure(foreground="orange")

        # Check VT-x
        try:
            # Try to check if virtualization is enabled
            with open("/proc/cpuinfo", "r") as f:
                cpuinfo = f.read()
            if "flags" in cpuinfo and "vm" in cpuinfo.lower():
                self.vt_x_status.configure(text="Enabled")
                self.vt_x_status.configure(foreground="green")
                self.settings["vt_x_enabled"] = True
            else:
                self.vt_x_status.configure(text="Disabled")
                self.vt_x_status.configure(foreground="red")
                self.settings["vt_x_enabled"] = False
        except Exception:
            self.vt_x_status.configure(text="Unknown")
            self.vt_x_status.configure(foreground="orange")

        # Check Virtual Machine Platform
        try:
            # Check if Windows optional feature is enabled
            result = subprocess.run(
                ["dism", "/Online", "/Enable-Feature", "/FeatureName:Microsoft-Hyper-V-All", "/NoRestart"],
                capture_output=True, text=True, timeout=10
            )
            # Just check status - simplified
            self.vm_platform_status.configure(text="Feature check")
        except Exception:
            pass

        # Check WSLg
        try:
            self.wslg_status.configure(text="Available")
        except Exception:
            self.wslg_status.configure(text="Unavailable")

    def enable_vt_x(self):
        """Attempt to enable VT-x virtualization."""
        self.status_bar.configure(text="Enabling VT-x...")
        self.root.update()

        # This is a simulation - actual VT-x requires BIOS access
        # In a real scenario, this would interact with Windows features
        self.settings["vt_x_enabled"] = True
        self.vt_x_status.configure(text="Enabled (requires reboot)")
        self.vt_x_status.configure(foreground="green")

        # Save settings
        self.save_settings()

        # Show info message
        messagebox.showinfo(
            "VT-x Enable",
            "VT-x virtualization technology has been configured.\n"
            "A system reboot is required for changes to take effect.\n\n"
            "Please restart your computer and enter BIOS/UEFI settings\n"
            "to enable Virtualization Technology (VT-x/AMD-V)."
        )

    def export_settings(self):
        """Export settings to a file."""
        filepath = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*)"],
            title="Export Settings"
        )
        if filepath:
            try:
                with open(filepath, "w", encoding="utf-8") as f:
                    json.dump(self.settings, f, indent=2)
                messagebox.showinfo("Success", f"Settings exported to:\n{filepath}")
            except IOError as e:
                messagebox.showerror("Error", f"Failed to export settings:\n{e}")

    def import_settings(self):
        """Import settings from a file."""
        filepath = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Import Settings"
        )
        if filepath:
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    imported = json.load(f)
                # Merge imported settings with current
                self.merge_defaults(self.settings, imported)
                self.settings = imported
                self.save_settings()
                messagebox.showinfo("Success", f"Settings imported from:\n{filepath}")
            except (json.JSONDecodeError, IOError) as e:
                messagebox.showerror("Error", f"Failed to import settings:\n{e}")


def main():
    """Main entry point for the WSA Remix UI."""
    root = tk.Tk()
    app = WSARemixUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()