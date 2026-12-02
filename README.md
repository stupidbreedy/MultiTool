# MultiTool

MultiTool is a simple Python script that puts 5 useful file tools in one place.

Downloads Cleaner - sorts a messy folder into Images, Videos, Docs, etc.
Image Resizer - makes images smaller so they take up less space.
Duplicate Finder - finds files that are copies of each other so you can delete the extras.
Bulk Downloader - downloads a whole list of links at once.
Big File Finder - searches files and folders and shows the biggest ones, you can filter by .zip or any type.

## How to use

    python file-toolbox.py

Pick a number from the menu and follow the prompts.

Or use commands directly:

    python file-toolbox.py clean ~/Downloads --dry-run
    python file-toolbox.py clean ~/Downloads
    python file-toolbox.py resize ./pics --max 1600 --quality 80
    python file-toolbox.py dupes ./pics
    python file-toolbox.py dupes ./pics --delete
    python file-toolbox.py download urls.txt --out ./downloads
    python file-toolbox.py big-file-finder ./ --top 10
    python file-toolbox.py big-file-finder ./ --type zip --top 20
    python file-toolbox.py big-file-finder ./ --type all --min-size 4.5GB

Big File Finder starts at 4.5GB by default. Change it with --min-size, for example --min-size 100MB.

For Bulk Downloader, make a urls.txt file with one link per line.

## What you need

Python 3.8+

Only one install, for Image Resizer:

    pip install Pillow

Everything else uses stuff that already comes with Python.
