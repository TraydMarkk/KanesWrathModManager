#!/usr/bin/env python3
"""
KWMM - Kane's Wrath Mod Manager
A simple mod manager for Command & Conquer 3: Kane's Wrath
"""

import os
import json
import shutil
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional, List
import glob


@dataclass
class Mod:
    """Represents a mod with its metadata."""
    name: str
    path: str
    skudef_file: str
    skudef_relative_path: str  # Path relative to game's data folder


@dataclass
class AppConfig:
    """Application configuration."""
    game_data_path: str = ""
    mods: List[dict] = None
    active_mod: Optional[str] = None  # Name of active mod, None for vanilla
    
    def __post_init__(self):
        if self.mods is None:
            self.mods = []


class ModManager:
    """Core mod management logic."""
    
    SKUDEF_FILENAME = "CNC3EP1_english_1.2.SkuDef"
    BACKUP_FILENAME = "CNC3EP1_english_1.2.SkuDef.vanilla"
    CONFIG_FILE = "kwmm_config.json"
    
    # Common installation paths to check
    COMMON_PATHS = [
        # Linux Steam paths
        "~/.steam/steam/steamapps/common/Command and Conquer 3 - Kanes Wrath",
        "~/.local/share/Steam/steamapps/common/Command and Conquer 3 - Kanes Wrath",
        "~/.steam/debian-installation/steamapps/common/Command and Conquer 3 - Kanes Wrath",
        # Flatpak Steam
        "~/.var/app/com.valvesoftware.Steam/.steam/steam/steamapps/common/Command and Conquer 3 - Kanes Wrath",
        # Windows Steam
        "C:/Program Files (x86)/Steam/steamapps/common/Command and Conquer 3 - Kanes Wrath",
        "C:/Program Files/Steam/steamapps/common/Command and Conquer 3 - Kanes Wrath",
        # Windows Origin/EA
        "C:/Program Files (x86)/Origin Games/Command and Conquer 3 Kanes Wrath",
        "C:/Program Files/EA Games/Command and Conquer 3 Kanes Wrath",
    ]
    
    def __init__(self):
        self.config_path = Path(__file__).parent / self.CONFIG_FILE
        self.config = self._load_config()
    
    def _load_config(self) -> AppConfig:
        """Load application configuration from file."""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    data = json.load(f)
                    return AppConfig(**data)
            except (json.JSONDecodeError, TypeError):
                pass
        return AppConfig()
    
    def _auto_detect_game_path(self) -> Optional[str]:
        """Try to find the game installation automatically."""
        # First check the program's own directory (user may have put KWMM in game folder)
        own_dir = Path(__file__).parent
        if (own_dir / self.SKUDEF_FILENAME).exists():
            return str(own_dir)
        
        # Then check common installation paths
        for path_str in self.COMMON_PATHS:
            path = Path(path_str).expanduser()
            skudef = path / self.SKUDEF_FILENAME
            if skudef.exists():
                return str(path)
        return None
    
    def _save_config(self):
        """Save application configuration to file."""
        with open(self.config_path, 'w') as f:
            json.dump(asdict(self.config), f, indent=2)
    
    def set_game_path(self, path: str) -> bool:
        """Set the game data path and verify it's valid."""
        skudef_path = Path(path) / self.SKUDEF_FILENAME
        if not skudef_path.exists():
            return False
        
        self.config.game_data_path = path
        self._ensure_backup()
        self._save_config()
        return True
    
    def _ensure_backup(self):
        """Ensure we have a backup of the original SkuDef file."""
        if not self.config.game_data_path:
            return
            
        game_path = Path(self.config.game_data_path)
        backup_path = game_path / self.BACKUP_FILENAME
        skudef_path = game_path / self.SKUDEF_FILENAME
        
        if not backup_path.exists() and skudef_path.exists():
            # Read and check if it's vanilla (no mod lines after set-exe)
            content = skudef_path.read_text()
            lines = content.strip().split('\n')
            
            # Check if first add-config is BonusContent (vanilla)
            is_vanilla = False
            for line in lines:
                if line.startswith('add-config'):
                    is_vanilla = 'BonusContent' in line
                    break
            
            if is_vanilla:
                shutil.copy(skudef_path, backup_path)
    
    def get_vanilla_content(self) -> str:
        """Get the vanilla SkuDef content."""
        if not self.config.game_data_path:
            return ""
            
        game_path = Path(self.config.game_data_path)
        backup_path = game_path / self.BACKUP_FILENAME
        
        if backup_path.exists():
            return backup_path.read_text()
        
        # Fallback to embedded vanilla content
        return """set-exe RetailExe\\1.2\\cnc3ep1.dat
add-config BonusContent\\config.txt
add-config Lang-english\\1.2\\config.txt
add-config EnglishAudio\\1.2\\config.txt
add-config Core\\1.2\\config.txt
add-config Meta\\1.2\\config.txt
add-config RetailExe\\1.2\\config.txt
add-config Movies\\1.0\\config.txt
add-search-path big:
"""
    
    def detect_mod_skudef(self, mod_path: str) -> Optional[tuple]:
        """
        Detect the .skudef file in a mod folder.
        Returns (skudef_filename, relative_path) or None.
        """
        mod_path = Path(mod_path)
        
        # Search for .skudef files
        skudef_files = list(mod_path.glob("*.skudef"))
        
        if not skudef_files:
            # Try looking in subdirectories
            skudef_files = list(mod_path.glob("**/*.skudef"))
        
        if not skudef_files:
            return None
        
        # Use the first found .skudef file
        skudef_file = skudef_files[0]
        
        # Calculate relative path from game data folder
        # The mod folder should be inside the game data folder
        if self.config.game_data_path:
            game_path = Path(self.config.game_data_path)
            try:
                relative = skudef_file.relative_to(game_path)
                return (skudef_file.name, str(relative).replace('/', '\\'))
            except ValueError:
                # Mod is not inside game folder - use just the mod folder name
                mod_folder_name = mod_path.name
                skudef_name = skudef_file.name
                if skudef_file.parent == mod_path:
                    return (skudef_name, f"{mod_folder_name}\\{skudef_name}")
                else:
                    # Nested structure
                    rel_to_mod = skudef_file.relative_to(mod_path)
                    return (skudef_name, f"{mod_folder_name}\\{str(rel_to_mod).replace('/', '\\')}")
        
        return (skudef_files[0].name, None)
    
    def add_mod(self, mod_path: str, name: Optional[str] = None) -> Optional[Mod]:
        """Add a mod to the manager."""
        detection = self.detect_mod_skudef(mod_path)
        if not detection:
            return None
        
        skudef_file, relative_path = detection
        
        if not name:
            # Use the skudef filename (without extension) as the mod name
            name = Path(skudef_file).stem
        
        # Check for duplicates
        for mod_dict in self.config.mods:
            if mod_dict['name'] == name:
                return None
        
        mod = Mod(
            name=name,
            path=mod_path,
            skudef_file=skudef_file,
            skudef_relative_path=relative_path or ""
        )
        
        self.config.mods.append(asdict(mod))
        self._save_config()
        return mod
    
    def remove_mod(self, mod_name: str):
        """Remove a mod from the manager."""
        if self.config.active_mod == mod_name:
            self.activate_vanilla()
        
        self.config.mods = [m for m in self.config.mods if m['name'] != mod_name]
        self._save_config()
    
    def get_mods(self) -> List[Mod]:
        """Get all registered mods."""
        return [Mod(**m) for m in self.config.mods]
    
    def _generate_modded_skudef(self, mod: Mod) -> str:
        """Generate a SkuDef file with the mod added."""
        vanilla = self.get_vanilla_content()
        lines = vanilla.split('\n')
        
        # Find the set-exe line and insert mod after it
        new_lines = []
        for line in lines:
            new_lines.append(line)
            if line.startswith('set-exe'):
                new_lines.append(f"add-config {mod.skudef_relative_path}")
        
        return '\n'.join(new_lines)
    
    def activate_mod(self, mod_name: str) -> bool:
        """Activate a mod by modifying the SkuDef file."""
        if not self.config.game_data_path:
            return False
        
        mod = None
        for m in self.config.mods:
            if m['name'] == mod_name:
                mod = Mod(**m)
                break
        
        if not mod:
            return False
        
        game_path = Path(self.config.game_data_path)
        skudef_path = game_path / self.SKUDEF_FILENAME
        
        # Generate and write the modded SkuDef
        content = self._generate_modded_skudef(mod)
        skudef_path.write_text(content)
        
        self.config.active_mod = mod_name
        self._save_config()
        return True
    
    def activate_vanilla(self) -> bool:
        """Restore the vanilla SkuDef file."""
        if not self.config.game_data_path:
            return False
        
        game_path = Path(self.config.game_data_path)
        skudef_path = game_path / self.SKUDEF_FILENAME
        
        content = self.get_vanilla_content()
        skudef_path.write_text(content)
        
        self.config.active_mod = None
        self._save_config()
        return True
    
    def get_active_mod(self) -> Optional[str]:
        """Get the name of the currently active mod."""
        return self.config.active_mod


class KWMMGUI:
    """Modern GUI for Kane's Wrath Mod Manager."""
    
    # Color scheme - dark military theme fitting C&C aesthetic
    COLORS = {
        'bg_dark': '#0a0e14',
        'bg_mid': '#141a22',
        'bg_light': '#1c242e',
        'accent': '#d4a535',  # Gold/amber - Kane's Wrath theme
        'accent_hover': '#e8b84a',
        'accent_dim': '#8a6b22',
        'text': '#e6e6e6',
        'text_dim': '#888888',
        'success': '#4a9f4a',
        'danger': '#9f4a4a',
        'border': '#2a3642',
    }
    
    def __init__(self):
        self.manager = ModManager()
        self.root = tk.Tk()
        self.root.title("KWMM - Kane's Wrath Mod Manager")
        self.root.geometry("700x550")
        self.root.minsize(600, 450)
        self.root.configure(bg=self.COLORS['bg_dark'])
        
        # Configure styles
        self._setup_styles()
        self._build_ui()
        self._refresh_mod_list()
    
    def _setup_styles(self):
        """Configure ttk styles for the dark theme."""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Frame styles
        style.configure('Dark.TFrame', background=self.COLORS['bg_dark'])
        style.configure('Mid.TFrame', background=self.COLORS['bg_mid'])
        style.configure('Card.TFrame', background=self.COLORS['bg_light'])
        
        # Label styles
        style.configure('Title.TLabel',
                       background=self.COLORS['bg_dark'],
                       foreground=self.COLORS['accent'],
                       font=('Rajdhani', 28, 'bold'))
        
        style.configure('Subtitle.TLabel',
                       background=self.COLORS['bg_dark'],
                       foreground=self.COLORS['text_dim'],
                       font=('Rajdhani', 11))
        
        style.configure('Header.TLabel',
                       background=self.COLORS['bg_mid'],
                       foreground=self.COLORS['text'],
                       font=('Rajdhani', 12, 'bold'))
        
        style.configure('Dark.TLabel',
                       background=self.COLORS['bg_dark'],
                       foreground=self.COLORS['text'],
                       font=('Rajdhani', 10))
        
        style.configure('Status.TLabel',
                       background=self.COLORS['bg_dark'],
                       foreground=self.COLORS['accent'],
                       font=('Rajdhani', 10, 'bold'))
        
        # Button styles
        style.configure('Accent.TButton',
                       background=self.COLORS['accent'],
                       foreground=self.COLORS['bg_dark'],
                       font=('Rajdhani', 10, 'bold'),
                       padding=(15, 8))
        style.map('Accent.TButton',
                 background=[('active', self.COLORS['accent_hover']),
                           ('pressed', self.COLORS['accent_dim'])])
        
        style.configure('Secondary.TButton',
                       background=self.COLORS['bg_light'],
                       foreground=self.COLORS['text'],
                       font=('Rajdhani', 10),
                       padding=(12, 6))
        style.map('Secondary.TButton',
                 background=[('active', self.COLORS['border'])])
        
        style.configure('Danger.TButton',
                       background=self.COLORS['danger'],
                       foreground=self.COLORS['text'],
                       font=('Rajdhani', 10),
                       padding=(12, 6))
        style.map('Danger.TButton',
                 background=[('active', '#b55555')])
        
        # Treeview style
        style.configure('Mod.Treeview',
                       background=self.COLORS['bg_light'],
                       foreground=self.COLORS['text'],
                       fieldbackground=self.COLORS['bg_light'],
                       borderwidth=0,
                       font=('Rajdhani', 11))
        style.configure('Mod.Treeview.Heading',
                       background=self.COLORS['bg_mid'],
                       foreground=self.COLORS['accent'],
                       font=('Rajdhani', 11, 'bold'))
        style.map('Mod.Treeview',
                 background=[('selected', self.COLORS['accent_dim'])],
                 foreground=[('selected', self.COLORS['text'])])
    
    def _build_ui(self):
        """Build the main UI."""
        # Main container
        main = ttk.Frame(self.root, style='Dark.TFrame')
        main.pack(fill='both', expand=True, padx=20, pady=20)
        
        # Header
        header = ttk.Frame(main, style='Dark.TFrame')
        header.pack(fill='x', pady=(0, 20))
        
        title = ttk.Label(header, text="KWMM", style='Title.TLabel')
        title.pack(side='left')
        
        subtitle = ttk.Label(header, text="Kane's Wrath Mod Manager", style='Subtitle.TLabel')
        subtitle.pack(side='left', padx=(10, 0), pady=(12, 0))
        
        # Game path section
        path_frame = ttk.Frame(main, style='Mid.TFrame')
        path_frame.pack(fill='x', pady=(0, 15), ipady=10, ipadx=10)
        
        path_header = ttk.Label(path_frame, text="GAME DATA FOLDER", style='Header.TLabel')
        path_header.pack(anchor='w', padx=10, pady=(5, 5))
        
        path_row = ttk.Frame(path_frame, style='Mid.TFrame')
        path_row.pack(fill='x', padx=10, pady=(0, 5))
        
        self.path_var = tk.StringVar(value=self.manager.config.game_data_path or "Not configured")
        path_label = ttk.Label(path_row, textvariable=self.path_var, style='Dark.TLabel')
        path_label.configure(background=self.COLORS['bg_mid'])
        path_label.pack(side='left', fill='x', expand=True)
        
        browse_btn = ttk.Button(path_row, text="Browse", style='Secondary.TButton',
                               command=self._browse_game_path)
        browse_btn.pack(side='right')
        
        autodetect_btn = ttk.Button(path_row, text="Auto-Detect", style='Secondary.TButton',
                                   command=self._auto_detect_game_path)
        autodetect_btn.pack(side='right', padx=(0, 5))
        
        # Mod list section
        list_frame = ttk.Frame(main, style='Dark.TFrame')
        list_frame.pack(fill='both', expand=True, pady=(0, 15))
        
        list_header = ttk.Frame(list_frame, style='Dark.TFrame')
        list_header.pack(fill='x', pady=(0, 10))
        
        ttk.Label(list_header, text="INSTALLED MODS", style='Header.TLabel').configure(
            background=self.COLORS['bg_dark'])
        ttk.Label(list_header, text="INSTALLED MODS", style='Header.TLabel').pack(side='left')
        
        # Status indicator
        self.status_var = tk.StringVar()
        self._update_status()
        status_label = ttk.Label(list_header, textvariable=self.status_var, style='Status.TLabel')
        status_label.pack(side='right')
        
        # Mod treeview
        tree_container = ttk.Frame(list_frame, style='Card.TFrame')
        tree_container.pack(fill='both', expand=True)
        
        self.mod_tree = ttk.Treeview(tree_container, style='Mod.Treeview',
                                      columns=('status', 'skudef'),
                                      show='headings', height=8)
        self.mod_tree.heading('status', text='Status')
        self.mod_tree.heading('skudef', text='SkuDef File')
        self.mod_tree.column('status', width=100, anchor='center')
        self.mod_tree.column('skudef', width=300)
        
        scrollbar = ttk.Scrollbar(tree_container, orient='vertical', command=self.mod_tree.yview)
        self.mod_tree.configure(yscrollcommand=scrollbar.set)
        
        self.mod_tree.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        # Action buttons
        btn_frame = ttk.Frame(main, style='Dark.TFrame')
        btn_frame.pack(fill='x')
        
        left_btns = ttk.Frame(btn_frame, style='Dark.TFrame')
        left_btns.pack(side='left')
        
        add_btn = ttk.Button(left_btns, text="➕ Add Mod", style='Accent.TButton',
                            command=self._add_mod)
        add_btn.pack(side='left', padx=(0, 10))
        
        remove_btn = ttk.Button(left_btns, text="Remove", style='Danger.TButton',
                               command=self._remove_mod)
        remove_btn.pack(side='left')
        
        right_btns = ttk.Frame(btn_frame, style='Dark.TFrame')
        right_btns.pack(side='right')
        
        vanilla_btn = ttk.Button(right_btns, text="Vanilla", style='Secondary.TButton',
                                command=self._activate_vanilla)
        vanilla_btn.pack(side='left', padx=(0, 10))
        
        activate_btn = ttk.Button(right_btns, text="▶ Activate Selected", style='Accent.TButton',
                                 command=self._activate_mod)
        activate_btn.pack(side='left')
    
    def _update_status(self):
        """Update the status display."""
        active = self.manager.get_active_mod()
        if active:
            self.status_var.set(f"● Active: {active}")
        else:
            self.status_var.set("● Vanilla")
    
    def _refresh_mod_list(self):
        """Refresh the mod list display."""
        # Clear existing
        for item in self.mod_tree.get_children():
            self.mod_tree.delete(item)
        
        active = self.manager.get_active_mod()
        
        for mod in self.manager.get_mods():
            status = "✓ ACTIVE" if mod.name == active else ""
            self.mod_tree.insert('', 'end', iid=mod.name,
                                values=(status, mod.skudef_relative_path),
                                text=mod.name)
        
        # Add name column header after insert
        self.mod_tree['columns'] = ('name', 'status', 'skudef')
        self.mod_tree.heading('name', text='Mod Name')
        self.mod_tree.heading('status', text='Status')
        self.mod_tree.heading('skudef', text='SkuDef Path')
        self.mod_tree.column('name', width=180)
        self.mod_tree.column('status', width=80, anchor='center')
        self.mod_tree.column('skudef', width=300)
        
        # Re-populate with name
        for item in self.mod_tree.get_children():
            self.mod_tree.delete(item)
        
        for mod in self.manager.get_mods():
            status = "✓ ACTIVE" if mod.name == active else ""
            self.mod_tree.insert('', 'end', iid=mod.name,
                                values=(mod.name, status, mod.skudef_relative_path))
        
        self._update_status()
    
    def _browse_game_path(self):
        """Open dialog to select game data folder."""
        path = filedialog.askdirectory(
            title="Select Kane's Wrath Data Folder",
            initialdir=self.manager.config.game_data_path or str(Path.home())
        )
        
        if path:
            if self.manager.set_game_path(path):
                self.path_var.set(path)
                messagebox.showinfo("Success", "Game data folder configured successfully!")
            else:
                messagebox.showerror("Error", 
                    f"Could not find {ModManager.SKUDEF_FILENAME} in the selected folder.\n\n"
                    "Please select the folder containing CNC3EP1_english_1.2.SkuDef")
    
    def _auto_detect_game_path(self):
        """Try to automatically find the game installation."""
        detected = self.manager._auto_detect_game_path()
        if detected:
            self.manager.set_game_path(detected)
            self.path_var.set(detected)
            messagebox.showinfo("Success", f"Found game installation:\n{detected}")
        else:
            messagebox.showwarning("Not Found", 
                "Could not automatically detect Kane's Wrath installation.\n\n"
                "Please use Browse to manually select the game data folder.")
    
    def _add_mod(self):
        """Add a new mod."""
        if not self.manager.config.game_data_path:
            messagebox.showwarning("Warning", "Please configure the game data folder first.")
            return
        
        path = filedialog.askdirectory(
            title="Select Mod Folder",
            initialdir=self.manager.config.game_data_path
        )
        
        if path:
            # Check if mod folder is in game directory
            game_path = Path(self.manager.config.game_data_path)
            mod_path = Path(path)
            
            try:
                mod_path.relative_to(game_path)
            except ValueError:
                messagebox.showerror("Error",
                    "The mod folder must be inside the game data folder.\n\n"
                    "Please move the mod folder into your game's data directory first.")
                return
            
            mod = self.manager.add_mod(path)
            if mod:
                self._refresh_mod_list()
                messagebox.showinfo("Success", f"Mod '{mod.name}' added successfully!")
            else:
                messagebox.showerror("Error",
                    "Could not find a .skudef file in the selected folder,\n"
                    "or a mod with this name already exists.")
    
    def _remove_mod(self):
        """Remove the selected mod."""
        selection = self.mod_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a mod to remove.")
            return
        
        mod_name = selection[0]
        if messagebox.askyesno("Confirm", f"Remove '{mod_name}' from the mod list?"):
            self.manager.remove_mod(mod_name)
            self._refresh_mod_list()
    
    def _activate_mod(self):
        """Activate the selected mod."""
        selection = self.mod_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a mod to activate.")
            return
        
        mod_name = selection[0]
        if self.manager.activate_mod(mod_name):
            self._refresh_mod_list()
            messagebox.showinfo("Success", f"'{mod_name}' is now active!")
        else:
            messagebox.showerror("Error", "Failed to activate mod.")
    
    def _activate_vanilla(self):
        """Restore vanilla game."""
        if self.manager.activate_vanilla():
            self._refresh_mod_list()
            messagebox.showinfo("Success", "Restored to vanilla game.")
        else:
            messagebox.showerror("Error", "Failed to restore vanilla.")
    
    def run(self):
        """Run the application."""
        self.root.mainloop()


def main():
    app = KWMMGUI()
    app.run()


if __name__ == "__main__":
    main()

