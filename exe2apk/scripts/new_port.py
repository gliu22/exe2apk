#!/usr/bin/env python3
"""Begin a port: a copy of the starter app under its own name, with the notes to fill in.

    python3 -I new_port.py <new folder> <package> "<name on the phone>" [GAME.EXE]
    python3 -I new_port.py ../starfall local.starfall "Star Fall" ../original/STAR.EXE

The package needs small letters and a dot; its last part also names the app file. Nothing that exists is written over.
The exe is copied to original/, which git leaves out: put the listing, the texts and all else taken from the game there.
"""
import hashlib, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STARTER = os.path.join(HERE, '..', 'assets', 'starter')
TODO = '''# To do

## Not built

## Guessed

## Not checked
'''
NOTES = '''# %s

What is true of this game only. Rules go into one document for each system, each line with its address as 0x401230.

- Exe: SHA-256 %s
- Screen size, and time per frame:
- Language and encoding of its texts:
- The game's own words for things, and what they are called here:
- Random numbers: address of the function, where the seed is set:
- Turn or tick, address of the main loop:
'''


def main():
    if len(sys.argv) not in (4, 5):
        sys.exit(__doc__)
    to, package, name = sys.argv[1:4]
    if not re.fullmatch(r'[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+', package):
        sys.exit('not a package name: ' + package)
    if re.search(r'[<>&"\\]', name):
        sys.exit('leave < > & " and \\ out of the name')
    if os.path.exists(to) and os.listdir(to):
        sys.exit('the folder is not empty: ' + to)
    exe, called = b'', 'GAME.EXE'
    if len(sys.argv) == 5:
        with open(sys.argv[4], 'rb') as f:
            exe = f.read()
        called = os.path.basename(sys.argv[4])
    short = package.split('.')[-1]
    for where, _, files in os.walk(STARTER):
        for f in files:
            inside = os.path.relpath(os.path.join(where, f), STARTER)
            if inside.startswith('.'):
                continue
            out = os.path.join(to, '.gitignore' if inside == 'gitignore' else inside.replace(
                os.path.join('local', 'mygame'), package.replace('.', os.sep)))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(os.path.join(where, f), encoding='utf-8') as src, open(out, 'w', encoding='utf-8') as dst:
                dst.write(src.read().replace('local.mygame', package).replace('mygame', short).replace('My Game', name)
                          .replace("'GAME.EXE'", repr(called))
                          .replace('"MyGame"', '"%s"' % short))
            shutil.copymode(os.path.join(where, f), out)
    for folder in ('docs', 'original'):
        os.makedirs(os.path.join(to, folder))
    # the port keeps its own copy: a game may need an instruction more
    shutil.copyfile(os.path.join(HERE, 'exe_run.py'), os.path.join(to, 'tools', 'exe_run.py'))
    if exe:
        with open(os.path.join(to, 'original', called), 'wb') as f:
            f.write(exe)
    for path, text in (('TODO.md', TODO), (os.path.join('docs', 'game.md'),
                                           NOTES % (name, hashlib.sha256(exe).hexdigest() if exe else ''))):
        with open(os.path.join(to, path), 'w', encoding='utf-8') as f:
            f.write(text)
    print('made %s; next: bash build.sh test there, then git init' % to)


if __name__ == '__main__':
    main()
