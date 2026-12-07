# MultiTool 1.0.3

MultiTool is a simple Python script that puts 12 useful file tools in one place.

Downloads Cleaner - sorts a messy folder into Images, Videos, Docs, etc.
Image Section - opens image tools: Image Resizer shrinks images, Image Converter changes format (png, jpg, webp, bmp, gif).
Duplicate Finder - finds duplicate files, asks if you want to delete the copies.
Recent Files - shows files changed in the last 7 days.
Setup Leftover Finder - finds setup.exe and .msi installers lying around.
Folder Size List - shows folders sorted by size.
Temp Cleaner - deletes temp junk.
Wifi Password Show - shows saved wifi passwords (Windows, run as admin to see them).
YouTube Downloader - opens a window, paste a link and download it.
Internet Speed Test - shows Mbps first, then MB/s.
Startup Cleaner - lists what starts with Windows, pick one to disable.
Broken Shortcut Finder - finds shortcuts whose target is gone.

## How to use

    python Main.py

Pick a number from the menu. Pick a folder from the list, you do not need to type paths. Setup Leftover Finder and Folder Size List have 0. All folders to search everything at once. Menu has colors. Press 0 to exit. After each tool it goes back to the menu.

If you dont wanna download it you can clone it:

    git clone https://github.com/stupidbreedy/MultiTool.git
    cd MultiTool
    python Main.py

Menu:

    MultiTool
    0. Exit
    1. Downloads Cleaner
    2. Image Section
    3. Duplicate Finder
    4. Recent Files
    5. Setup Leftover Finder
    6. Folder Size List
    7. Temp Cleaner
    8. Wifi Password Show
    9. YouTube Downloader
    10. Internet Speed Test
    11. Startup Cleaner
    12. Broken Shortcut Finder

## Commands

You can also use commands directly:

    python Main.py clean ~/Downloads --dry-run
    python Main.py clean ~/Downloads
    python Main.py resize ./pics --max 1600 --quality 80
    python Main.py image-convert ./pics photo.png --to jpg
    python Main.py dupes ./pics --delete
    python Main.py folder-size ./ --top 20
    python Main.py temp-cleaner --dry-run
    python Main.py wifi-passwords
    python Main.py youtube
    python Main.py speed-test
    python Main.py startup-cleaner
    python Main.py setup-leftovers
    python Main.py broken-shortcuts
    python Main.py recent-files

Duplicate Finder keeps the first file and asks delete the copies? [y/N]. Type Y to delete.

YouTube Downloader needs one extra install:

    pip install yt-dlp

## What you need

Python 3.8+

Install everything needed with:

    pip install -r requirements.txt

That gets Pillow (Image Resizer) and yt-dlp (YouTube Downloader). Everything else uses stuff that already comes with Python.
