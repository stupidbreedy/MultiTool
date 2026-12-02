# MultiTool

MultiTool is a simple Python script that puts 5 useful file tools in one place.

Downloads Cleaner - sorts a messy folder into Images, Videos, Docs, etc.
Image Resizer - makes images smaller so they take up less space.
Duplicate Finder - finds duplicate files, asks if you want to delete the copies.
Bulk Downloader - download the url you choose, https:// is auto-added.
Big File Finder - searches files and folders and shows the biggest ones, you can filter by .zip or any type.

## How to use

    python file-toolbox.py

Pick a number from the menu. Pick a folder from the list, you do not need to type paths. Big File Finder has 0. All folders to search everything at once. Menu has colors. Press Ctrl+P to exit anytime (if you see ^P press Enter, or type q).

Menu:

    MultiTool
    1. Downloads Cleaner
    2. Image Resizer
    3. Duplicate Finder
    4. Bulk Downloader
    5. Big File Finder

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

Big File Finder starts at 10GB by default. Change it with --min-size, for example --min-size 100MB.

Bulk Downloader in the menu takes 1 url at a time. Type example.com/file.zip and it becomes https://example.com/file.zip. Use direct file links ending in .zip, .mp4, etc. Websites like chat pages save as .html.

Duplicate Finder keeps the first file and asks delete the copies? [y/N]. Type Y to delete.

## What you need

Python 3.8+

Only one install, for Image Resizer:

    pip install Pillow

Everything else uses stuff that already comes with Python.
