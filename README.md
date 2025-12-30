# KWMM - Kane's Wrath Mod Manager

A simple, lightweight mod manager for **Command & Conquer 3: Kane's Wrath**.

![Python](https://img.shields.io/badge/Python-3.7+-blue)
![License](https://img.shields.io/badge/License-MIT-green)

## Features

- 🎮 **Easy Mod Switching** - Switch between mods with a single click
- 📁 **Automatic Detection** - Automatically finds `.skudef` files in mod folders  
- 💾 **Vanilla Backup** - Safely backs up your original config for easy restoration
- 🎨 **Dark Theme UI** - Sleek interface inspired by the C&C aesthetic
- ⚡ **Lightweight** - No external dependencies, just Python + tkinter

## How It Works

KWMM modifies the `CNC3EP1_english_1.2.SkuDef` file in your game's data folder. When you activate a mod, it adds the mod's `.skudef` file to the top of the load list. When you switch mods or restore vanilla, it regenerates the config file accordingly.

## Installation

### Requirements
- Python 3.7 or higher
- tkinter (usually included with Python)

### Linux (Arch)
```bash
sudo pacman -S python tk
```

### Linux (Ubuntu/Debian)
```bash
sudo apt install python3 python3-tk
```

### Windows
Python from python.org includes tkinter by default.

## Usage

### Running the Application
```bash
python kwmm.py
# or
python3 kwmm.py
```

### First Time Setup

1. **Set Game Data Folder** - Click "Browse" and navigate to your Kane's Wrath data folder. This is the folder containing `CNC3EP1_english_1.2.SkuDef`. 
   - **Steam**: `~/.steam/steam/steamapps/common/Command and Conquer 3 - Kanes Wrath/`
   - **Origin/EA App**: Check your EA Games installation folder

2. **Add Mods** - Click "Add Mod" and select a mod folder that's inside your game data directory. The mod folder should contain a `.skudef` file.

3. **Activate** - Select a mod and click "Activate Selected" to enable it.

4. **Restore Vanilla** - Click "Vanilla" to restore the original unmodded game.

### Mod Folder Structure

Mods should be placed inside your game's data folder with the following structure:
```
Kane's Wrath Data Folder/
├── CNC3EP1_english_1.2.SkuDef
├── Core/
├── RetailExe/
├── YourMod/                      # Your mod folder
│   └── YourMod_v1.0.skudef       # Mod's skudef file
└── ...
```

## Configuration

KWMM stores its configuration in `kwmm_config.json` in the same folder as the script:
- Game data folder path
- List of registered mods
- Currently active mod

The original `CNC3EP1_english_1.2.SkuDef` is backed up as `CNC3EP1_english_1.2.SkuDef.vanilla` on first run.

## Troubleshooting

### "Could not find SkuDef file"
Make sure you're selecting the correct game data folder - the one that contains `CNC3EP1_english_1.2.SkuDef`.

### "Mod folder must be inside game data folder"
KWMM requires mods to be placed inside the game's data folder. Move your mod folder there before adding it.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

You are free to use, modify, and distribute this software, but **you must include the original copyright notice and license** in any copies or substantial portions of the software. This means giving credit to the original author.

## Acknowledgments

- Electronic Arts / Westwood Studios for the Command & Conquer series
- The Kane's Wrath modding community

