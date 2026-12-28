#!/usr/bin/env python3
"""Ask the original, so that Checks can compare: python3 tools/cases.py [seed] [cases]

One function here for each rule. It fills the original's memory with random numbers, calls the original's code and
returns what it asked and what came back, both as numbers; Checks.original() gives the port the same. The answer should
hold everything that may change, and the seed afterwards. Use another seed after every fix.
"""
import os, random, sys
from exe_run import Exe, signed

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'original')
# the function that makes random numbers, and where it keeps its seed: read them from the listing
RAND, SEED = 0, 0


def roll(exe, rnd):
    seed = rnd.getrandbits(32)
    exe.w32(SEED, seed)
    got = exe.call(RAND)
    return [seed], [got, exe.r32(SEED)]


RULES = {'roll': roll}


def main():
    if not RAND:
        sys.exit('fill in RAND and SEED first')
    first, count = (int(a) for a in (sys.argv[1:] + ['1', '500'][len(sys.argv) - 1:]))
    exe = Exe(os.path.join(HERE, 'GAME.EXE'), os.path.join(HERE, 'asm.txt'))
    os.makedirs(os.path.join(HERE, 'cases'), exist_ok=True)
    for name, rule in RULES.items():
        rnd = random.Random(first)
        with open(os.path.join(HERE, 'cases', name + '.txt'), 'w') as f:
            for _ in range(count):
                asked, answer = rule(exe, rnd)
                f.write('%s => %s\n' % tuple(' '.join(str(signed(v, 4)) for v in half) for half in (asked, answer)))
        print('%s: %d cases' % (name, count))


if __name__ == '__main__':
    main()
