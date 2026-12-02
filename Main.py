import argparse
import hashlib
import os
import shutil
import ssl
import sys
import urllib.request
from pathlib import Path

TYPE_MAP = {
    'Images': {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.svg', '.heic', '.avif'},
    'Videos': {'.mp4', '.mov', '.avi', '.mkv', '.webm'},
    'Audio': {'.mp3', '.wav', '.flac', '.ogg', '.m4a'},
    'Docs': {'.pdf', '.doc', '.docx', '.txt', '.md', '.xls', '.xlsx', '.csv', '.ppt', '.pptx'},
    'Archives': {'.zip', '.rar', '.7z', '.tar', '.gz'},
    'Code': {'.py', '.js', '.html', '.css', '.json'},
    'Apps': {'.exe', '.msi', '.dmg', '.apk'},
}

def unique_dest(dest):
    if not dest.exists():
        return dest
    stem = dest.stem
    suffix = dest.suffix
    i = 1
    while True:
        cand = dest.with_name(stem + '_' + str(i) + suffix)
        if not cand.exists():
            return cand
        i += 1

def cmd_clean(src, dest=None, dry_run=False):
    src_p = Path(src).expanduser().resolve()
    if not src_p.is_dir():
        print('folder not found: ' + str(src_p))
        return
    if dest:
        dest_p = Path(dest).expanduser().resolve()
    else:
        dest_p = src_p
    moved = 0
    for f in src_p.iterdir():
        if not f.is_file():
            continue
        if f.name.startswith('.'):
            continue
        if f.name == Path(__file__).name:
            continue
        cat = 'Other'
        for name, exts in TYPE_MAP.items():
            if f.suffix.lower() in exts:
                cat = name
                break
        target_dir = dest_p / cat
        target = unique_dest(target_dir / f.name)
        if dry_run:
            print('[DRY] ' + f.name + ' -> ' + cat + '/' + target.name)
        else:
            print(f.name + ' -> ' + cat + '/' + target.name)
            target_dir.mkdir(parents=True, exist_ok=True)
            shutil.move(str(f), str(target))
            moved += 1
    if dry_run:
        print('dry run, nothing moved.')
    else:
        print('done. ' + str(moved) + ' file(s) moved.')

def cmd_resize(folder, out=None, max_size=1600, quality=80):
    try:
        from PIL import Image
    except ImportError:
        print('Pillow not installed. Run: pip install Pillow')
        return
    folder_p = Path(folder).expanduser().resolve()
    if out:
        out_p = Path(out).expanduser().resolve()
        out_p.mkdir(parents=True, exist_ok=True)
    else:
        out_p = None
    exts = {'.jpg', '.jpeg', '.png', '.webp'}
    files = []
    for f in folder_p.rglob('*'):
        if f.is_file() and f.suffix.lower() in exts:
            files.append(f)
    if not files:
        print('no images found.')
        return
    for f in files:
        try:
            with Image.open(f) as im:
                im.thumbnail((max_size, max_size))
                if out_p:
                    dest = out_p / f.relative_to(folder_p)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                else:
                    dest = f
                if dest.suffix.lower() == '.png':
                    im.save(dest)
                else:
                    if im.mode in ('RGBA', 'P'):
                        im = im.convert('RGB')
                    if not out_p:
                        dest = dest.with_suffix('.jpg')
                    im.save(dest, 'JPEG', quality=quality, optimize=True)
                print('ok: ' + f.name + ' -> ' + str(im.size[0]) + 'x' + str(im.size[1]))
        except Exception as e:
            print('skip ' + f.name + ': ' + str(e))
    print('done. ' + str(len(files)) + ' file(s) processed.')

def file_hash(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        while True:
            b = f.read(1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()

def cmd_dupes(folder, delete=False):
    folder_p = Path(folder).expanduser().resolve()
    files = []
    for f in folder_p.rglob('*'):
        if f.is_file():
            files.append(f)
    by_size = {}
    for f in files:
        try:
            s = f.stat().st_size
            if s not in by_size:
                by_size[s] = []
            by_size[s].append(f)
        except OSError:
            pass
    groups = []
    for size, flist in by_size.items():
        if len(flist) < 2 or size == 0:
            continue
        by_hash = {}
        for f in flist:
            try:
                hh = file_hash(f)
                if hh not in by_hash:
                    by_hash[hh] = []
                by_hash[hh].append(f)
            except OSError as e:
                print('skip ' + str(f) + ': ' + str(e))
        for hh, hlist in by_hash.items():
            if len(hlist) > 1:
                groups.append(hlist)
    if not groups:
        print('no duplicates found.')
        return
    total_waste = 0
    for g in groups:
        size = g[0].stat().st_size
        total_waste += size * (len(g) - 1)
        print(str(len(g)) + ' copies (' + str(round(size / 1024, 1)) + ' KB each):')
        for f in g:
            print('  ' + str(f))
    print('wasted: ' + str(round(total_waste / 1024 / 1024, 2)) + ' MB in ' + str(sum(len(g) - 1 for g in groups)) + ' extra files.')
    if delete:
        ans = ask('delete the copies? [y/N]: ').strip().lower()
        if ans == 'y':
            for g in groups:
                for f in g[1:]:
                    f.unlink()
                    print('deleted ' + str(f))
        else:
            print('cancelled.')

def cmd_download(listfile, out='./downloads'):
    out_p = Path(out).expanduser().resolve()
    out_p.mkdir(parents=True, exist_ok=True)
    list_p = Path(listfile).expanduser().resolve()
    if not list_p.is_file():
        print('list file not found: ' + str(list_p))
        print('make a urls.txt with one URL per line.')
        return
    urls = []
    for line in list_p.read_text().splitlines():
        s = line.strip()
        if s and not s.startswith(chr(35)):
            urls.append(fix_url(s))
    cmd_download_urls(urls, out)
def fix_url(s):
    s = s.strip()
    low = s.lower()
    if low.startswith('https://'):
        s = s[8:]
    elif low.startswith('http://'):
        s = s[7:]
    s = s.lstrip('/ ')
    return 'https://' + s
def cmd_download_urls(urls, out='./downloads'):
    out_p = Path(out).expanduser().resolve()
    out_p.mkdir(parents=True, exist_ok=True)
    if not urls:
        print('no urls.')
        return
    print(str(len(urls)) + ' url(s) to download -> ' + str(out_p))
    i = 1
    for url in urls:
        name = url.split('/')[-1].split('?')[0]
        if not name or '.' not in name:
            name = 'file_' + str(i) + '.html'
        dest = unique_dest(out_p / name)
        print('[' + str(i) + '/' + str(len(urls)) + '] ' + url)
        ok = download_one(url, dest)
        if ok:
            print('  saved -> ' + dest.name)
        i += 1
def download_one(url, dest):
    agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
    for attempt in [1, 2]:
        try:
            ctx = ssl.create_default_context()
            try:
                ctx.options |= ssl.OP_NO_TICKET
            except Exception:
                pass
            req = urllib.request.Request(url, headers={'User-Agent': agent})
            with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
                with open(dest, 'wb') as f:
                    shutil.copyfileobj(r, f)
            return True
        except Exception as e:
            msg = str(e)
            if 'INVALID_SESSION_ID' in msg and attempt == 1:
                continue
            print('  failed: ' + msg)
            try:
                if dest.exists():
                    dest.unlink()
            except Exception:
                pass
            return False
    return False

def fmt_size(n):
    if n >= 1024 ** 3:
        return str(round(n / 1024 ** 3, 2)) + ' GB'
    if n >= 1024 ** 2:
        return str(round(n / 1024 ** 2, 2)) + ' MB'
    if n >= 1024:
        return str(round(n / 1024, 1)) + ' KB'
    return str(n) + ' B'

def parse_size(s):
    if s is None:
        return 0
    s = s.strip().upper().replace(' ', '')
    mult = 1
    if s.endswith('GB'):
        mult = 1024 ** 3
        s = s[:-2]
    elif s.endswith('MB'):
        mult = 1024 ** 2
        s = s[:-2]
    elif s.endswith('KB'):
        mult = 1024
        s = s[:-2]
    elif s.endswith('B'):
        mult = 1
        s = s[:-1]
    try:
        return int(float(s) * mult)
    except ValueError:
        return 0

def norm_ext(t):
    if t is None:
        return None
    t = t.strip().lower()
    if t in ('all', '*', 'any', 'any types'):
        return None
    if t.startswith('.'):
        return t
    return '.' + t

def cmd_big_finder(folder, top=10, file_type=None, min_size='10GB'):
    folder_p = Path(folder).expanduser().resolve()
    if not folder_p.is_dir():
        print('folder not found: ' + str(folder_p))
        return
    ext = norm_ext(file_type)
    if min_size:
        min_bytes = parse_size(min_size)
    else:
        min_bytes = 0
    if ext:
        label = ext
    else:
        label = 'any type'
    files = []
    folder_sizes = {}
    for root, dirs, names in os.walk(folder_p):
        root_p = Path(root)
        for n in names:
            fp = root_p / n
            try:
                if ext and fp.suffix.lower() != ext:
                    continue
                s = fp.stat().st_size
                if s < min_bytes:
                    continue
                files.append((s, fp))
            except OSError:
                pass
    files.sort(reverse=True)
    total = 0
    for s, fp in files:
        total += s
    for root, dirs, names in os.walk(folder_p):
        root_p = Path(root)
        t = 0
        for n in names:
            try:
                t += (root_p / n).stat().st_size
            except OSError:
                pass
        folder_sizes[root_p] = t
    ordered = sorted(folder_sizes.keys(), key=lambda p: len(p.parts), reverse=True)
    for p in ordered:
        parent = p.parent
        if parent in folder_sizes and parent != p:
            folder_sizes[parent] += folder_sizes[p]
    top_folders = sorted(folder_sizes.items(), key=lambda kv: kv[1], reverse=True)[:top]
    print('Big File Finder: ' + str(folder_p))
    if min_size:
        print('filter: ' + label + ', min ' + str(min_size) + ' - ' + str(len(files)) + ' file(s), ' + fmt_size(total) + ' total')
    else:
        print('filter: ' + label + ' - ' + str(len(files)) + ' file(s), ' + fmt_size(total) + ' total')
    print('top ' + str(min(top, len(files))) + ' biggest files:')
    if not files:
        print('  (no files match)')
    for s, fp in files[:top]:
        try:
            rel = fp.relative_to(folder_p)
        except ValueError:
            rel = fp
        print('  ' + fmt_size(s).rjust(10) + '  ' + str(rel))
    print('top ' + str(len(top_folders)) + ' biggest folders:')
    for fp, s in top_folders:
        try:
            rel = fp.relative_to(folder_p)
            if str(rel) == '.':
                name = '.'
            else:
                name = str(rel)
        except ValueError:
            name = str(fp)
        print('  ' + fmt_size(s).rjust(10) + '  ' + name + '/')

def cmd_size(folder, top=10):
    return cmd_big_finder(folder, top)
def cmd_big_finder_many(folders, top=10, file_type=None, min_size='10GB'):
    ext = norm_ext(file_type)
    if min_size:
        min_bytes = parse_size(min_size)
    else:
        min_bytes = 0
    if ext:
        label = ext
    else:
        label = 'any type'
    files = []
    for folder in folders:
        folder_p = Path(folder).expanduser().resolve()
        if not folder_p.is_dir():
            continue
        for root, dirs, names in os.walk(folder_p):
            root_p = Path(root)
            for n in names:
                fp = root_p / n
                try:
                    if ext and fp.suffix.lower() != ext:
                        continue
                    s = fp.stat().st_size
                    if s < min_bytes:
                        continue
                    files.append((s, fp))
                except OSError:
                    pass
    files.sort(reverse=True)
    total = 0
    for s, fp in files:
        total += s
    print('Big File Finder: all folders (' + str(len(folders)) + ' locations)')
    if min_size:
        print('filter: ' + label + ', min ' + str(min_size) + ' - ' + str(len(files)) + ' file(s), ' + fmt_size(total) + ' total')
    else:
        print('filter: ' + label + ' - ' + str(len(files)) + ' file(s), ' + fmt_size(total) + ' total')
    print('top ' + str(min(top, len(files))) + ' biggest files:')
    if not files:
        print('  (no files match)')
    for s, fp in files[:top]:
        print('  ' + fmt_size(s).rjust(10) + '  ' + str(fp))
def ask(prompt):
    try:
        s = input(prompt)
    except KeyboardInterrupt:
        raise SystemExit
    except EOFError:
        raise SystemExit
    if chr(16) in s:
        raise SystemExit
    if '^P' in s or '^p' in s:
        raise SystemExit
    if s.strip().lower() in ('q', 'exit', 'quit'):
        raise SystemExit
    return s
def col(s, n):
    try:
        if not sys.stdout.isatty():
            return s
    except Exception:
        return s
    return '\033[' + str(n) + 'm' + s + '\033[0m'
def enable_color():
    try:
        if os.name == 'nt':
            os.system('')
    except Exception:
        pass
def pick_folder(allow_all=None):
    home = Path.home()
    cur = Path.cwd()
    options = [
        ('Downloads', home / 'Downloads'),
        ('Documents', home / 'Documents'),
        ('Pictures', home / 'Pictures'),
        ('Videos', home / 'Videos'),
        ('Desktop', home / 'Desktop'),
        ('Music', home / 'Music'),
        ('Current folder', cur),
    ]
    avail = []
    for label, p in options:
        if p.exists():
            avail.append((label, p))
    print(col('Pick a folder:', 36))
    if allow_all:
        print('  ' + col('0', 32) + '. All folders - search everything')
    for i, (label, p) in enumerate(avail, 1):
        print('  ' + col(str(i), 32) + '. ' + label + ' (' + str(p) + ')')
    print('  ' + col(str(len(avail) + 1), 32) + '. Other - type a path')
    choice = ask(col('pick [0-' + str(len(avail) + 1) + ']: ', 33) if allow_all else col('pick [1-' + str(len(avail) + 1) + ']: ', 33)).strip()
    if allow_all and choice == '0':
        return None
    if choice.isdigit():
        n = int(choice)
        if 1 <= n <= len(avail):
            return str(avail[n - 1][1])
        return ask('type folder path: ').strip() or '.'
    if not choice:
        return str(avail[0][1])
    return choice
def all_roots():
    home = Path.home()
    cur = Path.cwd()
    roots = []
    for p in [home / 'Downloads', home / 'Documents', home / 'Pictures', home / 'Videos', home / 'Desktop', home / 'Music', cur, home]:
        if p.exists():
            s = str(p)
            found = False
            for r in roots:
                if str(r) == s:
                    found = True
                    break
            if not found:
                roots.append(p)
    return roots
def menu():
    print(col('MultiTool', 36))
    print(col('Pick one (Ctrl+P to exit):', 33))
    print('  ' + col('1', 32) + '. Downloads Cleaner - organize a messy folder')
    print('  ' + col('2', 32) + '. Image Resizer - shrink images')
    print('  ' + col('3', 32) + '. Duplicate Finder - find duplicates')
    print('  ' + col('4', 32) + '. Bulk Downloader - download the url you choose')
    print('  ' + col('5', 32) + '. Big File Finder - search files + folders by .zip or any type')
    choice = ask(col('choice [1-5]: ', 33)).strip()
    if choice == '1':
        src = pick_folder()
        dry = ask('dry run first? [Y/n]: ').strip().lower() != 'n'
        cmd_clean(src, dry_run=dry)
    elif choice == '2':
        folder = pick_folder()
        cmd_resize(folder)
    elif choice == '3':
        folder = pick_folder()
        cmd_dupes(folder, True)
    elif choice == '4':
        s = ask('https://').strip()
        if not s:
            print('no url.')
            return
        full = fix_url(s)
        print('Where to save?')
        out = pick_folder()
        cmd_download_urls([full], out)
    elif choice == '5':
        folder = pick_folder(True)
        ftype = ask('file type [.zip, .mp4, or all]: ').strip() or 'all'
        msize = ask('min size [10GB]: ').strip() or '10GB'
        if folder is None:
            cmd_big_finder_many(all_roots(), file_type=ftype, min_size=msize)
        else:
            cmd_big_finder(folder, file_type=ftype, min_size=msize)
    else:
        print('invalid choice.')

def main():
    try:
        enable_color()
        if len(sys.argv) == 1:
            menu()
            return
        p = argparse.ArgumentParser(description='file-toolbox: Downloads Cleaner, Image Resizer, Duplicate Finder, Bulk Downloader, Big File Finder')
        sub = p.add_subparsers(dest='cmd', required=True)
        a = sub.add_parser('clean', aliases=['downloads-cleaner'], help='Downloads Cleaner - organize folder by file type')
        a.add_argument('src', help='folder to clean, e.g. ~/Downloads')
        a.add_argument('--dest', default=None, help='where to create Images/Docs/... folders (default: same as src)')
        a.add_argument('--dry-run', action='store_true')
        b = sub.add_parser('resize', aliases=['image-resizer'], help='Image Resizer - shrink images')
        b.add_argument('folder')
        b.add_argument('--out', default=None, help='output folder (default: overwrite in place)')
        b.add_argument('--max', type=int, default=1600)
        b.add_argument('--quality', type=int, default=80)
        c = sub.add_parser('dupes', aliases=['duplicate-finder'], help='Duplicate Finder - find duplicates')
        c.add_argument('folder')
        c.add_argument('--delete', action='store_true', help='ask to delete extras')
        d = sub.add_parser('download', aliases=['bulk-downloader'], help='Bulk Downloader - download many urls')
        d.add_argument('listfile', help='text file with one URL per line')
        d.add_argument('--out', default='./downloads')
        e = sub.add_parser('big-file-finder', aliases=['size', 'find-big'], help='Big File Finder - search files + folders by type')
        e.add_argument('folder', nargs='?', default='.')
        e.add_argument('--top', type=int, default=10)
        e.add_argument('--type', dest='file_type', default=None, help='filter: zip, .mp4, or all (default: all)')
        e.add_argument('--min-size', default='10GB', help='only show bigger than this, e.g. 10GB (default: 10GB)')
        args = p.parse_args()
        if args.cmd == 'clean':
            cmd_clean(args.src, args.dest, args.dry_run)
        elif args.cmd == 'resize':
            cmd_resize(args.folder, args.out, args.max, args.quality)
        elif args.cmd == 'dupes':
            cmd_dupes(args.folder, args.delete)
        elif args.cmd == 'download':
            cmd_download(args.listfile, args.out)
        elif args.cmd in ('big-file-finder', 'size', 'find-big'):
            cmd_big_finder(args.folder, args.top, args.file_type, args.min_size)
    except SystemExit:
        print('bye')
        return

if __name__ == '__main__':
    main()
