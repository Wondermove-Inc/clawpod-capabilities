"""What the kit wrote, so that it never touches anything else.

    <project>/out/          results: pictures, films, .blend
    <project>/3d-kit/       everything else: kit/ samples/ fonts/ live/ work/ (looks, drafts, frames, caches, logs)

`written.tsv` in 3d-kit lists each file: with size and time for files the user may also handle, without for those inside 3d-kit.
A file that is not on the list, or was changed since, belongs to the user: it stays, and the kit writes beside it under another name.
"""
import hashlib
import os
import re

NOTE = 'written.tsv'
INSIDE = re.compile(r'^(\d{4,}|part|tag|camera|turning)(\.png)?(\.(png|jpg|npz))?$')      # what the kit puts into folders of its own
KIT = os.path.dirname(os.path.abspath(__file__))


class Own:
    _told = False

    def __init__(self, base):
        self.base = os.path.abspath(base)
        n = 1
        while True:
            self.home = os.path.join(self.base, '3d-kit' + (f'-{n}' if n > 1 else ''))
            if not os.path.exists(self.home) or any(os.path.exists(os.path.join(self.home, *p)) for p in ((NOTE,), ('kit', 'render3d.py'))):
                break
            n += 1

    # ---- the list ----
    def _read(self):
        try:
            with open(os.path.join(self.home, NOTE), encoding='utf-8', errors='replace') as f:
                rows = [l.rstrip('\n').split('\t') for l in f]
        except OSError:
            return {}
        out, here = {}, self._key(self.home) + '/'
        for r in rows:                                                # a line that is damaged counts for nothing: what it named is then the user's
            if len(r) == 3 and r[1].isdigit() and r[2].isdigit():
                out[r[0]] = int(r[1]), int(r[2])
            elif len(r) == 1 and r[0].startswith(here):
                out[r[0]] = ()
        return out

    def _key(self, path):
        path = os.path.abspath(path)
        try:
            path = os.path.relpath(path, self.base)
        except ValueError:                                            # another drive on Windows
            pass
        return path.replace(os.sep, '/')

    def _add(self, path, mark=()):
        note, line = os.path.join(self.home, NOTE), '\t'.join([self._key(path), *map(str, mark)]) + '\n'
        try:
            os.makedirs(self.home, exist_ok=True)
            with open(note, 'a+b') as f:
                f.seek(0, 2)
                if f.tell():
                    f.seek(-1, 2)
                    line = line if f.read(1) == b'\n' else '\n' + line      # after a line that was cut off
                f.write(line.encode('utf-8'))
        except OSError as e:                                          # a list that cannot be written never stops a render
            if not self._told:
                self._told = True
                print(f'· {note} cannot be written ({e.strerror}): files made now will not be cleaned up later')

    @staticmethod
    def _mark(path):
        s = os.stat(path)
        return s.st_size, s.st_mtime_ns

    def mine(self, path):
        """Written by the kit and not changed since."""
        k, rows = self._key(path), self._read()
        return k in rows and (not rows[k] or (os.path.isfile(path) and rows[k] == self._mark(path)))

    # ---- places to write ----
    def free(self, path, also=()):
        """The path itself when nothing of the user's is there, else 'name 2.ext', 'name 3.ext'. also: endings that are written beside it."""
        stem, ext = os.path.splitext(path)
        n, p, taken = 1, stem, lambda p: any(os.path.lexists(p + e) and not self.mine(p + e) for e in (ext, *also))
        while taken(p):
            n += 1
            p = f'{stem} {n}'
        return p + ext

    def wrote(self, path):
        """A finished file outside 3d-kit, as it is now."""
        self._add(path, self._mark(path))
        return path

    def note(self, path):
        """A file of the kit that changes all the time (answers, notes)."""
        if not self.mine(path):
            self._add(path)

    def work(self, *names):
        """A path below 3d-kit/work for a file or a folder of numbered pictures; its parent exists."""
        p = self.free(os.path.join(self.home, 'work', *names))
        if not self.mine(p):
            self._add(p)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        return p

    # ---- taking away ----
    def drop(self, path):
        """Delete what the kit wrote there; of a folder only the files it puts into such folders. Returns the bytes."""
        if not os.path.lexists(path) or not self.mine(path):
            return 0
        if not os.path.isdir(path) or os.path.islink(path):
            n = os.lstat(path).st_size
            os.remove(path)
            return n
        n = 0
        for f in os.listdir(path):
            q = os.path.join(path, f)
            if INSIDE.match(f) and os.path.isfile(q):
                n += os.path.getsize(q)
                os.remove(q)
        self._rmdir(path)
        return n

    @staticmethod
    def _rmdir(path):
        try:
            os.rmdir(path)                                            # only when nothing is left in it
        except OSError:
            pass

    def drop_below(self, *names):
        """All of its own files below 3d-kit/work/<names>."""
        top = self._key(os.path.join(self.home, 'work', *names)) + '/'
        n = sum(self.drop(os.path.join(self.base, k)) for k in self._read() if k.startswith(top))
        self._empty(os.path.join(self.home, 'work', *names))
        return n

    def _empty(self, top):
        for d, _, _ in sorted(os.walk(top), reverse=True):
            self._rmdir(d)

    def clean(self, only_say=False):
        """Everything of the kit inside 3d-kit, the kit itself too. Results in out/, scripts, and whatever else lies there stay. Says what goes and what stays."""
        busy = [f for d, _, fs in os.walk(os.path.join(self.home, 'work')) for f in fs if f.endswith('_progress.txt') and _running(os.path.join(d, f))]
        if busy:
            print(f'· {busy[0][:-13]} is still being rendered: nothing was removed. Afterwards the same command cleans up')
            return False
        rows, here = self._read(), self._key(self.home) + '/'
        gone = []
        for k in rows:
            p = os.path.join(self.base, k)
            if k.startswith(here) and os.path.lexists(p) and self.mine(p):
                gone += [os.path.join(p, f) for f in os.listdir(p) if INSIDE.match(f)] if os.path.isdir(p) else [p]
        work = sum(os.path.getsize(p) for p in gone)
        if os.path.normcase(os.path.dirname(KIT)) == os.path.normcase(self.home):
            with open(os.path.join(KIT, 'files.txt'), encoding='utf-8') as f:
                code = [os.path.join(self.home, *k.split('/')) for k, h in (l.split('\t') for l in f.read().split('\n') if l) if h == '-' or h == digest(os.path.join(self.home, *k.split('/')))]
            code += [os.path.join(d, f) for d, _, fs in os.walk(self.home) if os.path.basename(d) == '__pycache__' for f in fs if f.endswith('.pyc')]
            gone += [p for p in code if os.path.isfile(p)]
        gone = {os.path.normcase(p) for p in gone + [os.path.join(self.home, NOTE)] if os.path.isfile(p)}
        whole = sum(os.path.getsize(p) for p in gone)
        left = [os.path.relpath(os.path.join(d, f), self.base) for d, _, fs in os.walk(self.home) for f in fs if os.path.normcase(os.path.join(d, f)) not in gone]
        results = [k for k in rows if not k.startswith(here) and os.path.exists(os.path.join(self.base, k))]
        print(f'· removed {work / 1e6:.1f} MB of frames, drafts, looks, caches and logs and {(whole - work) / 1e6:.1f} MB of kit from {self.home}')
        if left:
            print('· not made by the kit, or changed since, and left where it is: ' + ', '.join(left[:20]) + (f' and {len(left) - 20} more' if len(left) > 20 else ''))
        if results:
            print('· results that stay: ' + ', '.join(results))
        if not only_say:
            for p in gone:
                os.remove(p)
            self._empty(self.home)
        return True


def digest(path):
    """Tells whether a shipped file is still as it was."""
    try:
        with open(path, 'rb') as f:
            return hashlib.sha256(f.read()).hexdigest()[:16]
    except OSError:
        return ''


def _running(path):
    """Is the render that writes this note still at work?"""
    with open(path, encoding='utf-8', errors='replace') as f:
        text = f.read()
    m = re.search(r'^pid (\d+)$', text, re.M)
    return bool(m) and not text.startswith(('finished', 'STOPPED')) and alive(int(m[1]))


def alive(pid):
    if os.name == 'nt':                                               # os.kill would end the process there
        import ctypes
        k = ctypes.windll.kernel32
        h, code = k.OpenProcess(0x1000, False, pid), ctypes.c_ulong()
        if not h:
            return False
        k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return code.value == 259
    try:
        with open(f'/proc/{pid}/stat') as f:
            return f.read().rsplit(')', 1)[1].split()[0] != 'Z'       # ended, only not yet noticed by its parent
    except OSError:
        pass
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True
