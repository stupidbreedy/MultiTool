# MultiTool 1.0.2

MultiTool is a simple Python script that puts 10 useful file tools in one place.

Downloads Cleaner - sorts a messy folder into Images, Videos, Docs, etc.
Image Resizer - makes images smaller so they take up less space.
Duplicate Finder - finds duplicate files, asks if you want to delete the copies.
Bulk Downloader - download the url you choose, https:// is auto-added.
Big File Finder - safe big files only, skips Windows itself. Filter by .zip or any type.
Folder Size List - shows folders sorted by size.
Temp Cleaner - deletes temp junk.
Wifi Password Show - shows saved wifi passwords (Windows, run as admin to see them).
YouTube Downloader - opens a window, paste a link and download it.
Internet Speed Test - shows Mbps first, then MB/s.

## How to use

    python Main.py

Pick a number from the menu. Pick a folder from the list, you do not need to type paths. Big File Finder and Folder Size List have 0. All folders to search everything at once. Menu has colors. Press 0 to exit. After each tool it goes back to the menu.

If you dont wanna download it you can clone it:

    git clone https://github.com/stupidbreedy/MultiTool.git
    cd MultiTool
    python Main.py

Menu:

    MultiTool
    0. Exit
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

    python Main.py clean ~/Downloads --dry-run
    python Main.py clean ~/Downloads
    python Main.py resize ./pics --max 1600 --quality 80
    python Main.py dupes ./pics --delete
    python Main.py download urls.txt --out ./downloads
    python Main.py big-file-finder ./ --top 10
    python Main.py big-file-finder ./ --type zip --top 20
    python Main.py big-file-finder ./ --type all --min-size 2.5GB
    python Main.py folder-size ./ --top 20
    python Main.py temp-cleaner --dry-run
    python Main.py wifi-passwords
    python Main.py youtube
    python Main.py speed-test

Big File Finder starts at 2.5GB by default and skips Windows system folders. Change it with --min-size, for example --min-size 100MB. If nothing is over your min size it shows the biggest files found instead.

Bulk Downloader in the menu takes 1 url at a time. Type example.com/file.zip and it becomes https://example.com/file.zip. Use direct file links ending in .zip, .mp4, etc. Websites like chat pages save as .html.

Duplicate Finder keeps the first file and asks delete the copies? [y/N]. Type Y to delete.

YouTube Downloader needs one extra install:

    pip install yt-dlp

## What you need

Python 3.8+

Install everything needed with:

    pip install -r requirements.txt

That gets Pillow (Image Resizer) and yt-dlp (YouTube Downloader). Everything else uses stuff that already comes with Python.
