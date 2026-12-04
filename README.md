# MultiTool

MultiTool is a simple Python script that puts 10 useful file tools in one place.

Downloads Cleaner - sorts a messy folder into Images, Videos, Docs, etc.
Image Resizer - makes images smaller so they take up less space.
Duplicate Finder - finds duplicate files, asks if you want to delete the copies.
Bulk Downloader - download the url you choose, https:// is auto-added.
Big File Finder - safe big files only, skips Windows itself. Filter by .zip or any type.
Folder Size List - shows folders sorted by size.
Temp Cleaner - deletes temp junk.
Wifi Password Show - shows saved wifi passwords (Windows).
YouTube Downloader - opens a window, paste a link and download it.
Internet Speed Test - shows Mbps first, then MB/s.

## How to use

    python file-toolbox.py

Pick a number from the menu. Pick a folder from the list, you do not need to type paths. Big File Finder and Folder Size List have 0. All folders to search everything at once. Menu has colors. Press Ctrl+P to exit anytime (if you see ^P press Enter, or type q).

Menu:

    MultiTool
    1. Downloads Cleaner
    2. Image Resizer
    3. Duplicate Finder
    4. Bulk Downloader
    5. Big File Finder
    6. Folder Size List
    7. Temp Cleaner
    8. Wifi Password Show
    9. YouTube Downloader
    10. Internet Speed Test

## Commands

You can also use commands directly:

    python file-toolbox.py clean ~/Downloads --dry-run
    python file-toolbox.py clean ~/Downloads
    python file-toolbox.py resize ./pics --max 1600 --quality 80
    python file-toolbox.py dupes ./pics --delete
    python file-toolbox.py download urls.txt --out ./downloads
    python file-toolbox.py big-file-finder ./ --top 10
    python file-toolbox.py big-file-finder ./ --type zip --top 20
    python file-toolbox.py big-file-finder ./ --type all --min-size 10GB
    python file-toolbox.py folder-size ./ --top 20
    python file-toolbox.py temp-cleaner --dry-run
    python file-toolbox.py wifi-passwords
    python file-toolbox.py youtube
    python file-toolbox.py speed-test

Big File Finder starts at 10GB by default and skips Windows system folders. Change it with --min-size, for example --min-size 100MB.

Bulk Downloader in the menu takes 1 url at a time. Type example.com/file.zip and it becomes https://example.com/file.zip. Use direct file links ending in .zip, .mp4, etc. Websites like chat pages save as .html.

Duplicate Finder keeps the first file and asks delete the copies? [y/N]. Type Y to delete.

YouTube Downloader needs one extra install:

    pip install yt-dlp

## What you need

Python 3.8+

Only installs you may need:

    pip install Pillow
    pip install yt-dlp

Everything else uses stuff that already comes with Python.
