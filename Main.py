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
def is_system_path(p):
    s = str(p).lower().replace('/', '\\')
    for bad in ['\\windows', '\\program files', '\\programdata', 'system volume information', '$recycle.bin', '\\appdata\\local\\microsoft\\']:
        if bad in s:
            return True
    return False

def cmd_big_finder(folder, top=10, file_type=None, min_size='2.5GB'):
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
    skipped = 0
    print('scanning ' + str(folder_p) + ' ...')
    for root, dirs, names in os.walk(folder_p):
        root_p = Path(root)
        if is_system_path(root_p):
            dirs[:] = []
            continue
        keep = []
        for d in dirs:
            if is_system_path(root_p / d):
                skipped += 1
            else:
                keep.append(d)
        dirs[:] = keep
        for n in names:
            fp = root_p / n
            try:
                if is_system_path(fp):
                    skipped += 1
                    continue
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
    print('safe files only - Windows itself skipped')
    if min_size:
        print('filter: ' + label + ', min ' + str(min_size) + ' - ' + str(len(files)) + ' file(s), ' + fmt_size(total) + ' total')
    else:
        print('filter: ' + label + ' - ' + str(len(files)) + ' file(s), ' + fmt_size(total) + ' total')
    print('top ' + str(min(top, len(files))) + ' biggest files:')
    if not files:
        print('  (no files over ' + str(min_size) + ')')
        print('  showing biggest found instead - try a smaller min size like 1GB:')
        shown = []
        for root, dirs, names in os.walk(folder_p):
            root_p = Path(root)
            if is_system_path(root_p):
                dirs[:] = []
                continue
            keep2 = []
            for d in dirs:
                if not is_system_path(root_p / d):
                    keep2.append(d)
            dirs[:] = keep2
            for n in names:
                fp = root_p / n
                try:
                    if is_system_path(fp):
                        continue
                    if ext and fp.suffix.lower() != ext:
                        continue
                    shown.append((fp.stat().st_size, fp))
                except OSError:
                    pass
        shown.sort(reverse=True)
        for s, fp in shown[:top]:
            try:
                rel = fp.relative_to(folder_p)
            except ValueError:
                rel = fp
            print('  ' + fmt_size(s).rjust(10) + '  ' + str(rel))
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
def cmd_folder_list(folder, top=20):
    folder_p = Path(folder).expanduser().resolve()
    if not folder_p.is_dir():
        print('folder not found: ' + str(folder_p))
        return
    folder_sizes = {}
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
    ranked = sorted(folder_sizes.items(), key=lambda kv: kv[1], reverse=True)
    print('Folder Size List: ' + str(folder_p))
    shown = 0
    for fp, s in ranked:
        if s <= 0:
            continue
        try:
            rel = fp.relative_to(folder_p)
            if str(rel) == '.':
                name = '.'
            else:
                name = str(rel)
        except ValueError:
            name = str(fp)
        print('  ' + fmt_size(s).rjust(10) + '  ' + name + '/')
        shown += 1
        if shown >= top:
            break
    if shown == 0:
        print('  (empty)')
def temp_dirs():
    out = []
    for v in [os.getenv('TEMP'), os.getenv('TMP')]:
        if v:
            p = Path(v)
            if p.exists():
                out.append(p)
    win_temp = Path('C:/Windows/Temp')
    if win_temp.exists():
        out.append(win_temp)
    local_temp = Path.home() / 'AppData' / 'Local' / 'Temp'
    if local_temp.exists():
        dup = False
        for r in out:
            if str(r).lower() == str(local_temp).lower():
                dup = True
                break
        if not dup:
            out.append(local_temp)
    return out
def cmd_temp_cleaner(dry_run=None):
    dirs = temp_dirs()
    if not dirs:
        print('no temp folders found.')
        return
    files = []
    total = 0
    for d in dirs:
        for root, _, names in os.walk(d):
            root_p = Path(root)
            for n in names:
                fp = root_p / n
                try:
                    s = fp.stat().st_size
                    total += s
                    files.append(fp)
                except OSError:
                    pass
    print('Temp Cleaner found ' + str(len(files)) + ' file(s), ' + fmt_size(total))
    if dry_run is None:
        ans = ask('delete temp files? [y/N]: ').strip().lower()
        go = ans == 'y'
    else:
        go = not dry_run
    if not go:
        print('cancelled.')
        return
    freed = 0
    gone = 0
    for fp in files:
        try:
            freed += fp.stat().st_size
            fp.unlink()
            gone += 1
        except OSError:
            pass
    for d in dirs:
        for root, subdirs, _ in os.walk(d, topdown=False):
            for sub in subdirs:
                try:
                    Path(root, sub).rmdir()
                except OSError:
                    pass
    print('deleted ' + str(gone) + ' file(s), freed ' + fmt_size(freed))
def cmd_wifi_passwords():
    if os.name != 'nt':
        print('wifi passwords only works on Windows.')
        return
    import subprocess
    import locale
    def run_netsh(args):
        try:
            r = subprocess.run(['netsh'] + args, capture_output=True, timeout=20)
            out = r.stdout
            for enc in ['utf-8', locale.getpreferredencoding(False), 'mbcs', 'cp850', 'cp437']:
                try:
                    t = out.decode(enc)
                    if 'profile' in t.lower() or 'key' in t.lower() or 'wlan' in t.lower():
                        return t
                except Exception:
                    pass
            return out.decode('utf-8', errors='ignore')
        except Exception:
            return ''
    text = run_netsh(['wlan', 'show', 'profiles'])
    if not text or 'profile' not in text.lower():
        print('could not read wifi profiles. run as admin and try again.')
        return
    names = []
    for line in text.splitlines():
        low = line.lower()
        if 'all user profile' in low and ':' in line:
            parts = line.split(':', 1)
            nm = parts[1].strip()
            if nm:
                names.append(nm)
    if not names:
        print('no saved wifi found.')
        return
    print('saved wifi (' + str(len(names)) + '):')
    for nm in names:
        detail = run_netsh(['wlan', 'show', 'profile', 'name=' + nm, 'key=clear'])
        if not detail:
            print('  ' + nm + ' : (run as admin to see it)')
            continue
        low2 = detail.lower()
        if 'access denied' in low2 or 'run as administrator' in low2 or 'elevation' in low2:
            print('  ' + nm + ' : (run as admin to see it)')
            continue
        pwd = ''
        open_net = False
        for line in detail.splitlines():
            ll = line.lower()
            if 'security key' in ll and 'absent' in ll:
                open_net = True
            if 'key content' in ll and ':' in line:
                pwd = line.split(':', 1)[1].strip()
                break
        if pwd:
            print('  ' + nm + ' : ' + pwd)
        elif open_net:
            print('  ' + nm + ' : (open network, no password)')
        else:
            print('  ' + nm + ' : (run as admin to see it)')
def cmd_speed_test():
    import time
    urls = ['https://speed.cloudflare.com/__down?bytes=10000000', 'https://speed.cloudflare.com/__down?bytes=25000000']
    print('Speed Test - downloading test files...')
    best = 0
    for url in urls:
        want = int(url.rsplit('=', 1)[1])
        t0 = time.time()
        got = 0
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=30) as r:
                while True:
                    chunk = r.read(256 * 1024)
                    if not chunk:
                        break
                    got += len(chunk)
            dt = time.time() - t0
            if dt <= 0:
                dt = 1
            mbps = got * 8 / dt / 1000000
            mbs = got / dt / 1000000
            if mbps > best:
                best = mbps
            print('  ' + fmt_size(got) + ' in ' + str(round(dt, 1)) + 's = ' + str(round(mbps, 1)) + ' Mbps (' + str(round(mbs, 1)) + ' MB/s)')
        except Exception as e:
            print('  failed: ' + str(e))
    if best > 0:
        print('best: ' + str(round(best, 1)) + ' Mbps (' + str(round(best / 8, 1)) + ' MB/s)')
def cmd_youtube_downloader(url=None, out=None):
    try:
        import tkinter as tk
        from tkinter import filedialog, ttk
        has_gui = True
    except Exception:
        has_gui = False
    if out is None:
        try:
            out = str(Path.home() / 'Downloads')
        except Exception:
            out = '.'
    if not has_gui:
        print('YouTube Downloader (no window available, using terminal)')
        if url is None:
            url = ask('paste youtube link: ').strip()
        if not url:
            print('no url.')
            return
        print('save to: ' + out)
        download_youtube(url, out)
        return
    win = tk.Tk()
    win.title('YouTube Downloader')
    win.geometry('560x400')
    win.minsize(520, 360)
    win.configure(bg='gray12')
    box = {'url': url, 'out': out}
    head = tk.Label(win, text='YouTube Downloader', font=('Arial', 16, 'bold'), bg='gray12', fg='white')
    head.pack(pady=(18, 2))
    sub = tk.Label(win, text='Paste a link below and hit Download', font=('Arial', 10), bg='gray12', fg='gray70')
    sub.pack(pady=(0, 10))
    ent = tk.Entry(win, width=56, font=('Arial', 11), bg='gray25', fg='white', insertbackground='white', relief='flat')
    ent.pack(padx=20, ipady=6)
    if url:
        ent.insert(0, url)
    ent.focus_set()
    out_lab = tk.Label(win, text='Save to: ' + box['out'], font=('Arial', 9), bg='gray12', fg='gray70')
    out_lab.pack(pady=(10, 2))
    btns = tk.Frame(win, bg='gray12')
    btns.pack(pady=(6, 4))
    try:
        st = ttk.Style()
        st.theme_use('clam')
        st.configure('TProgressbar', background='green', troughcolor='gray20', bordercolor='gray12', lightcolor='green', darkcolor='green')
    except Exception:
        pass
    bar = ttk.Progressbar(win, mode='indeterminate', length=440)
    stat = tk.Label(win, text=' ', font=('Arial', 10), wraplength=500, bg='gray12', fg='gray80')
    stat.pack(pady=(4, 8))
    def pick():
        d = filedialog.askdirectory(initialdir=box['out'])
        if d:
            box['out'] = d
            out_lab.config(text='Save to: ' + d)
    def go():
        import threading
        link = ent.get().strip()
        if not link:
            stat.config(text='paste a link first', fg='red')
            return
        stat.config(text='downloading...', fg='cyan')
        bar.pack(pady=(2, 6))
        bar.start(12)
        jr = threading.Thread(target=run_dl, args=(link,), daemon=True)
        jr.start()
    def run_dl(link):
        try:
            ok = download_youtube(link, box['out'])
            bar.stop()
            bar.pack_forget()
            if ok:
                stat.config(text='done - saved to ' + box['out'], fg='green')
            else:
                stat.config(text='failed - need a real video link (pip install yt-dlp first?)', fg='red')
        except Exception as e:
            bar.stop()
            bar.pack_forget()
            stat.config(text='failed: ' + str(e)[:100], fg='red')
    b1 = tk.Button(btns, text='Choose folder', command=pick, width=16, pady=4, bg='gray30', fg='white', activebackground='gray40', relief='flat')
    b1.pack(side='left', padx=6)
    b2 = tk.Button(btns, text='Download', command=go, width=16, pady=4, bg='green', fg='white', activebackground='dark green', relief='flat')
    b2.pack(side='left', padx=6)
    win.mainloop()
def download_youtube(url, out):
    try:
        import yt_dlp
    except Exception:
        print('need yt-dlp for youtube. run: pip install yt-dlp')
        return False
    try:
        Path(out).mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    opts = {'format': 'best', 'outtmpl': str(Path(out) / '%(title)s.%(ext)s'), 'quiet': True, 'no_warnings': True}
    try:
        with yt_dlp.YoutubeDL(opts) as y:
            y.download([url])
        print('saved -> ' + out)
        return True
    except Exception as e:
        print('failed: ' + str(e)[:200])
        return False
def cmd_big_finder_many(folders, top=10, file_type=None, min_size='2.5GB'):
    ext = norm_ext(file_type)
    if min_size:
        min_bytes = parse_size(min_size)
    else:
        min_bytes = 0
    if ext:
        label = ext
    else:
        label = 'any type'
    print('scanning all folders ...')
    files = []
    for folder in folders:
        folder_p = Path(folder).expanduser().resolve()
        if not folder_p.is_dir():
            continue
        if is_system_path(folder_p):
            continue
        for root, dirs, names in os.walk(folder_p):
            root_p = Path(root)
            if is_system_path(root_p):
                dirs[:] = []
                continue
            keep = []
            for d in dirs:
                if not is_system_path(root_p / d):
                    keep.append(d)
            dirs[:] = keep
            for n in names:
                fp = root_p / n
                try:
                    if is_system_path(fp):
                        continue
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
    print('safe files only - Windows itself skipped')
    if min_size:
        print('filter: ' + label + ', min ' + str(min_size) + ' - ' + str(len(files)) + ' file(s), ' + fmt_size(total) + ' total')
    else:
        print('filter: ' + label + ' - ' + str(len(files)) + ' file(s), ' + fmt_size(total) + ' total')
    print('top ' + str(min(top, len(files))) + ' biggest files:')
    if not files:
        print('  (no files over ' + str(min_size) + ' - try a smaller min size like 1GB)')
    for s, fp in files[:top]:
        print('  ' + fmt_size(s).rjust(10) + '  ' + str(fp))
def ask(prompt):
    try:
        s = input(prompt)
    except KeyboardInterrupt:
        raise SystemExit
    except EOFError:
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
    while True:
        print(col('-------------------------', 35))
        print(col('--------', 35) + col('MultiTool', 95) + col('--------', 35))
        print(col('-------------------------', 35))
        print(col('Pick one:', 32))
        print('  ' + col('0', 32) + '. Exit')
        print('  ' + col('1', 32) + '. Downloads Cleaner - organize a messy folder')
        print('  ' + col('2', 32) + '. Image Resizer - shrink images')
        print('  ' + col('3', 32) + '. Duplicate Finder - find duplicates')
        print('  ' + col('4', 32) + '. Bulk Downloader - download the url you choose')
        print('  ' + col('5', 32) + '. Big File Finder - safe big files, skips Windows')
        print('  ' + col('6', 32) + '. Folder Size List - show folders sorted by size')
        print('  ' + col('7', 32) + '. Temp Cleaner - delete temp junk')
        print('  ' + col('8', 32) + '. Wifi Password Show - show saved wifi passwords')
        print('  ' + col('9', 32) + '. YouTube Downloader - paste a link in a window')
        print('  ' + col('10', 32) + '. Internet Speed Test - quick download test')
        choice = ask(col('choice [0-10]: ', 33)).strip()
        if choice == '0':
            print('bye')
            return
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
                continue
            full = fix_url(s)
            print('Where to save?')
            out = pick_folder()
            cmd_download_urls([full], out)
        elif choice == '5':
            folder = pick_folder(True)
            ftype = ask('file type [.zip, .mp4, or all]: ').strip() or 'all'
            msize = ask('min size [2.5GB]: ').strip() or '2.5GB'
            if folder is None:
                cmd_big_finder_many(all_roots(), file_type=ftype, min_size=msize)
            else:
                cmd_big_finder(folder, file_type=ftype, min_size=msize)
        elif choice == '6':
            folder = pick_folder(True)
            if folder is None:
                for r in all_roots():
                    cmd_folder_list(str(r))
            else:
                cmd_folder_list(folder)
        elif choice == '7':
            cmd_temp_cleaner()
        elif choice == '8':
            cmd_wifi_passwords()
        elif choice == '9':
            cmd_youtube_downloader()
        elif choice == '10':
            cmd_speed_test()
        else:
            print('invalid choice.')

def main():
    try:
        enable_color()
        if len(sys.argv) == 1:
            menu()
            return
        p = argparse.ArgumentParser(description='file-toolbox: Downloads Cleaner, Image Resizer, Duplicate Finder, Bulk Downloader, Big File Finder, Folder Size List, Temp Cleaner, Wifi Password Show, YouTube Downloader, Speed Test')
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
        e.add_argument('--min-size', default='2.5GB', help='only show bigger than this, e.g. 2.5GB (default: 2.5GB)')
        f = sub.add_parser('folder-size', aliases=['folder-size-list'], help='Folder Size List - show folders sorted by size')
        f.add_argument('folder', nargs='?', default='.')
        f.add_argument('--top', type=int, default=20)
        g = sub.add_parser('temp-cleaner', aliases=['temp-clean'], help='Temp Cleaner - delete temp junk')
        g.add_argument('--dry-run', action='store_true', help='only show what would be deleted')
        h = sub.add_parser('wifi-passwords', aliases=['wifi-show'], help='Wifi Password Show - show saved wifi passwords')
        i = sub.add_parser('youtube', aliases=['youtube-downloader'], help='YouTube Downloader - paste a link in a window')
        i.add_argument('url', nargs='?', default=None)
        i.add_argument('--out', default=None)
        j = sub.add_parser('speed-test', aliases=['speedtest'], help='Internet Speed Test - quick download test')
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
        elif args.cmd in ('folder-size', 'folder-size-list'):
            cmd_folder_list(args.folder, args.top)
        elif args.cmd in ('temp-cleaner', 'temp-clean'):
            cmd_temp_cleaner(args.dry_run)
        elif args.cmd in ('wifi-passwords', 'wifi-show'):
            cmd_wifi_passwords()
        elif args.cmd in ('youtube', 'youtube-downloader'):
            cmd_youtube_downloader(args.url, args.out)
        elif args.cmd in ('speed-test', 'speedtest'):
            cmd_speed_test()
    except SystemExit:
        print('bye')
        return

if __name__ == '__main__':
    main()
    
