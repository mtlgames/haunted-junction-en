"""Static map of the game's scenes: per scene and step, the pages, sprite lists, voices and next scenes its code reaches.

The main loop calls table 80064270[scene](task) for task 0 (scene u16 at 80136B34) and task 1 (80136B36); most
handlers call their own table[step] (step u16 at 80136A44 + 2*task). F_800142AC(task, scene, step, ret scene, ret step)
pushes, F_80014334(task) pops back.
usage: python -X utf8 tools/scenes.py [SCENE..]     hex scene numbers; default all
       python -X utf8 tools/scenes.py --who ADDR    scenes and steps that reach a page or list address
"""
import argparse
import collections
import functools
import struct

import pages
import spawn
from xref import BASE, CODE, Asm

SCENE_TABLE, SCENES = 0x80064270, 53
PUSH, POP = 0x800142AC, 0x80014334
VARS = {0x80136B34: "scene", 0x80136A44: "step"}
DATA = (0x80064600, 0x80080000)


@functools.cache
def asm():
    return Asm()


@functools.cache
def index():
    return {i[0]: n for n, i in enumerate(asm().ins)}


def u32(a):
    return struct.unpack_from("<I", asm().exe, a - BASE)[0]


@functools.cache
def func(a):
    """Instructions from a to the end of its function (the last jr $ra before the next known start)."""
    ins, n, out = asm().ins, index()[a], []
    far = a
    while n < len(ins) and len(out) < 1500:
        i = ins[n]
        out.append(i)
        if i[1].startswith("b") or i[1] == "j":
            try:
                far = max(far, int(i[2].split(", ")[-1], 16))
            except ValueError:
                pass
        if i[1] == "jr" and i[2] == "$ra" and i[0] >= far:
            out.append(ins[n + 1])
            break
        n += 1
    return out


@functools.cache
def step_table(scene):
    """(table address, step handlers) of a scene; ('', [handler]) when the scene function does the work itself."""
    h = u32(SCENE_TABLE + 4 * scene)
    b = func(h)
    if any(i[1] == "jalr" for i in b) and len(b) < 60:
        for i in b:
            if i[1] == "addiu" and i[3] and DATA[0] <= i[3] < DATA[1]:
                t, out = i[3], []
                while CODE[0] <= u32(t + 4 * len(out)) < CODE[1] and (not out or t + 4 * len(out) not in tables()):
                    out.append(u32(t + 4 * len(out)))
                return t, out
    return 0, [h]


@functools.cache
def tables():
    """Data addresses the code loads: a step table ends where the next one starts."""
    return {i[3] for i in asm().ins if i[3] and DATA[0] <= i[3] < DATA[1]}


@functools.cache
def busy():
    """Engine functions: called from many places, so what they reach says nothing about a scene."""
    return {f for f, c in asm().calls.items() if len(c) > 12}


@functools.cache
def reach(a, depth=4):
    """Every instruction of the function at a and of the scene code it calls."""
    seen, todo, out = {a}, [(a, depth)], []
    while todo:
        f, d = todo.pop()
        b = func(f)
        out.append(b)
        for i in b:
            if i[1] == "jal" and d:
                t = int(i[2], 16)
                if t not in seen and t not in busy() and t in index() and t != PUSH:
                    seen.add(t)
                    todo.append((t, d - 1))
    return out


@functools.cache
def known():
    """(page addresses, list addresses)."""
    return {a: p for a, p in pages.pages()}, dict(spawn.lists())


def near_imm(body, n, reg, back=12):
    """Immediate last put in reg before (or in the delay slot of) the call at body[n]."""
    for i in [body[n + 1]] + body[n - 1:max(0, n - back):-1] if n + 1 < len(body) else body[n - 1:max(0, n - back):-1]:
        p = i[2].split(", ")
        if p[0] == reg:
            if i[1] in ("ori", "addiu") and p[1] == "$zero":
                return int(p[2], 0)
            if i[1] == "move" and p[1] == "$zero":
                return 0
            return None
    return None


def scan(a):
    """What the step handler at a reaches: {'pages': {addr}, 'lists': {addr}, 'next': {(scene, step)}, ...}."""
    ps, ls = known()
    out = collections.defaultdict(set)
    for body in reach(a):
        for n, i in enumerate(body):
            if i[1] == "jal" and int(i[2], 16) == PUSH:
                out["push"].add((near_imm(body, n, "$a1"), near_imm(body, n, "$a2")))
            if i[1] == "jal" and int(i[2], 16) == POP:
                out["pop"].add(1)
            va = i[3]
            if va is None:
                continue
            for v, name in VARS.items():
                if va in (v, v + 2):
                    out["set"].add((name, next((near_imm(body, m, body[m][2].split(", ")[0])
                                                for m in range(n, min(n + 5, len(body))) if body[m][1] == "sh"), None)))
            if not DATA[0] <= va < DATA[1]:
                continue
            cands = [va, va + 1]
            for k in range(16):  # a table of pointers, indexed by character or step
                w = u32(va + 4 * k)
                if not DATA[0] <= w < 0x80088000:
                    break
                cands += [w, w + 1]
                for j in range(8):
                    x = u32((w & ~3) + 4 * j)
                    if not DATA[0] <= x < 0x80088000:
                        break
                    cands += [x, x + 1]
            for c in cands:
                if c in ps:
                    out["pages"].add(c)
                if c in ls and (spawn.text(ls[c])):
                    out["lists"].add(c)
    return out


def first_text(a, n=2):
    p = known()[0][a]
    ts = [pages.files()[f][2][k] for f, line, c, _ in p if f < pages.KNJS for k in range(line, line + c)]
    return p and f"{pages.files()[p[0][0]][0] if p[0][0] < pages.KNJS else '-'} " + " / ".join(t for t in ts if t)[:44 * n]


def fmt(pairs):
    return " ".join(f"{'?' if a is None else a if isinstance(a, str) else format(a, '02x')}:"
                    f"{'?' if b is None else format(b, 'x')}" for a, b in sorted(pairs, key=str))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scene", nargs="*", type=lambda s: int(s, 16))
    ap.add_argument("--who", type=lambda s: int(s, 16))
    ap.add_argument("--brief", action="store_true", help="counts only")
    a = ap.parse_args()
    unseen = set(known()[0])
    for s in a.scene or range(SCENES):
        t, hs = step_table(s)
        if not a.who:
            print(f"== scene {s:02x} table {t:08x} {len(hs)} steps")
        for k, h in enumerate(hs):
            r = scan(h)
            unseen -= r["pages"]
            if a.who:
                if a.who in r["pages"] | r["lists"]:
                    print(f"scene {s:02x} step {k:x} F_{h:08x}")
                continue
            print(f"  {k:2x} F_{h:08x} push {fmt(r['push'])} set {fmt(r['set'])}{' pop' if r['pop'] else ''} "
                  f"pages {len(r['pages'])} lists {len(r['lists'])}")
            if not a.brief:
                for p in sorted(r["pages"]):
                    print(f"       page {p:08x} {first_text(p, 1)}")
                for x in sorted(r["lists"]):
                    print(f"       list {x:08x} " + " | ".join(z[2] for z in spawn.text(known()[1][x]))[:90])
    if not a.scene and not a.who:
        print(f"{len(unseen)} of {len(known()[0])} pages not linked to a scene by this static map (tables are followed for 16 entries):", " ".join(f"{x:08x}" for x in sorted(unseen)))


if __name__ == "__main__":
    main()
