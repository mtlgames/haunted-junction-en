"""Phase-8 tour: every screen of the English disc as contact sheets for the visual-QA reviewers, beside the original's.

usage: python -X utf8 tools/tour.py                 the English disc -> sheets in work/qa/tour/, one id for each sheet
       python -X utf8 tools/tour.py --jp            the original disc -> work/qa/tour_jp/, same ids (once is enough)
       python -X utf8 tools/tour.py --only REGEX    only the cases whose name matches
       --rom CUE  --jobs N  --sheets (no emulator, sheets and checks from the shots there are)  --check (the checks alone)
Cases: the scenes of tools/debug/scenes.lua (a scene with a typing script is read to its end, box by box, walk.lua; any
other gives one shot), the player's routes in tools/routes/flow_*.txt, the save cards of STRESS, and SPRITES (graphics
only an event in a match shows). Shots: work/qa/run/<disc>/<case>/.
One emulator run boots cold and stops just before the opening; every case starts from that state, which saves 1580 frames
each. The state belongs to one build (its SHA-1 is in the name). A case that finished on this build is not run again.
On the English disc every text the build drew (build/<name>.json) is looked for in the shots, pixel by pixel
(drawn.py); what a case shows goes to work/qa/cover/<case>/log.txt for the skill's textcover.py, the list of all texts to
build/strings.tsv. Exit 1 if a case failed to run or reach its scene.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import drawn  # noqa: E402  (tools/debug)
import menus  # noqa: E402
import save  # noqa: E402  (tools/debug)
import screens  # noqa: E402
import story  # noqa: E402
import textproof  # noqa: E402  (tools/debug)
from build import sha1  # noqa: E402
from disc import ROM  # noqa: E402
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
from pool import current, mark, run_cmd, run_pool  # noqa: E402

EMU = Path(SKILL) / "scripts/emu.py"
SHEET = Path(SKILL) / "scripts/sheet.py"
QA = ROOT / "work/qa"
BOOT = 1580          # frames from power-on to just before the opening, where warp.lua acts
WAIT = 2400          # seconds for a case, the time it queues for an emulator slot included
DEMO, OPENING = "howto_demo_", "opening_"
BOX = "0,8,320,96"   # the text box of a dialogue scene
TILES = {True: 8, False: 3}  # shots on a sheet: text boxes, whole frames
LUA = ("tools/debug/warp.lua", "tools/debug/scenes.lua", "tools/debug/walk.lua", "tools/debug/sprites.lua")
FLOW = ROOT / "tools/debug/flow.lua"
LOAD = ROOT / "tools/routes/load.txt"

# Save cards the game itself would only hold after many hours: name -> slots (tools/debug/save.py)
STRESS = {"cards_full": ["mutsuki,29,2,7", "kazumi,32,2,7", "haruto,26,1,7"],
          "cards_cleared": ["kazumi,33,2,7", "mutsuki,33,1,3", "haruto,33,0,1"],
          "cards_first": ["haruto,0,0,0", "-", "mutsuki,1,1,0"]}
# Warps shot whole as well as read (the badge message stands below the words after a win): case -> scene
WHOLE = {f"badge_{foe}": f"won_haruto_{foe}" for foe in ("nino", "kagamiko", "giant", "hanako", "redmantle", "bluehanten")}
# What the game shows by itself after a moment a warp can force, without any button: case -> scene
AFTER = {"after_gameover": "match_gameover", "after_continue": "match_tries", "after_clear": "match_clear",
         "after_versus_win": "versus_win_1", "after_again": "versus_again", "after_save": "save_done",
         "after_load": "load_sure", "after_unlock": "unlock_1", "after_credits": "credits_the_end"}
# The whole hard-mode ending as the player sees it, all its scenes in order (a warp into the middle of it leaves letters
# of the page before on the screen): case -> lead
ENDINGS = {"played_ending_haruto": 0, "played_ending_mutsuki": 1, "played_ending_kazumi": 2}
# Graphics only an event in a match shows (docs/re/graphics.md, rows 9, 10, 13), put on a scene that has them loaded:
# case -> (scene, frame, {id, x, y, z, flags} ..)
SPRITES = {"sprite_badge": ("won_haruto_nino", 880, "{914,112,205,0,0x2000},{905,112,4,0,0x2000},{906,212,4,0,0x2000}"),
           "sprite_labels": ("match_nino", 1800, "{0x374,60,60,0,0x110C},{0x375,60,60,0,0x110D},{0x374,150,60,0,0x110C},"
                             "{0x376,150,60,0,0x110D},{0x374,240,60,0,0x110C},{0x377,240,60,0,0x110D},{0x37A,60,140,0,0x110E}")}


def names():
    rows = (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines()
    return [r.split("\t")[0] for r in rows if r and not r.startswith("#")]


def typed():
    """The scenes whose text a typing script writes, and the page each one starts with."""
    pages = {e["id"] for n in story.names() for e in story.load(n) if "boxes" in e}
    return {n: f"{p:08X}" for n, p in textproof.expected().items() if f"{p:08X}" in pages}


def steps(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    return ";".join(ln for ln in lines if ln and not ln.startswith("#"))


def flows():
    return {p.stem: p for p in sorted((ROOT / "tools/routes").glob("flow_*.txt"))}


def paced(case):
    """Shot again and again while the game runs on."""
    return case in STRESS or case in AFTER or case in ENDINGS or case in flows()


def command(case, rom, out, state, reads):
    """The emu.py arguments of a case, without the disc."""
    cmd = [sys.executable, "-X", "utf8", str(EMU), rom, "--out", str(out)]
    if case in STRESS:
        card = QA / f"cards/{case}.mcd"
        return cmd + ["--sav", str(card), "--route-str", steps(LOAD), "--shot-every", "60"]
    cmd += ["--state-in", str(state)]
    if case in flows():
        return cmd + ["--route", str(flows()[case]), "--script", "tools/debug/flow.lua"]
    cmd += ["--script", "tools/debug/warp.lua"]
    if case in SPRITES:
        scene, at, put = SPRITES[case]
        return cmd + ["--script", "tools/debug/sprites.lua", "--var", f"SCENE='{scene}'", "--var", "STAY=1", "--var",
                      f"AT={at}", "--var", f"SPRITES={{{put}}}", "--shots", str(at + 14), "--frames", str(at + 20)]
    if case in AFTER:
        return cmd + ["--script", "tools/debug/flow.lua", "--var", f"SCENE='{AFTER[case]}'", "--var", "STAY=1", "--frames",
                      "6500"]
    if case in ENDINGS:
        return cmd + ["--script", "tools/debug/flow.lua", "--var", "SCENE='explore'", "--var",
                      f"EXPLORE={{15,0,{ENDINGS[case]},33}}", "--var", "XPOKE={[0x801367DC]={2,0}}", "--var", "STAY=1",
                      "--var", "PRESS='400-20000/150:circle'", "--frames",  # one of them with the cast's portraits
                      "14200" if ENDINGS[case] == 0 else "11000"]
    cmd += ["--var", f"SCENE='{WHOLE.get(case, case)}'"]
    if not (case in reads or case.startswith(OPENING)):
        return cmd + ["--frames", "9000"]
    mode = ["EVERY=80", "FROM=20"] if case.startswith(OPENING) else [
        f"IDLE={2500 if case.startswith((DEMO, 'ending_')) else 700}"]
    cmd += ["--script", "tools/debug/walk.lua", "--var", "STAY=1", "--frames", "30000" if case.startswith(DEMO) else "9000"]
    return cmd + [a for m in mode for a in ("--var", m)]


def boot(rom, digest):
    """The state every case starts from, made once for a build."""
    state = QA / f"run/boot_{Path(rom).stem[:12]}_{digest[:10]}.sstate"
    if not state.exists():
        for old in state.parent.glob(f"boot_{Path(rom).stem[:12]}_*.sstate"):  # of earlier builds
            old.unlink()
        out = QA / "run/_boot"
        out.mkdir(parents=True, exist_ok=True)
        code = run_cmd([sys.executable, "-X", "utf8", str(EMU), rom, "--out", str(out), "--frames", str(BOOT), "--state-out",
                        str(state)], out.parent / "boot.log", WAIT)
        if code or not state.exists():
            sys.exit(f"tour: the boot run failed ({code}), see {out.parent / 'boot.log'}")
    return state


def play(case, rom, runs, state, reads):
    out = runs / case
    shutil.rmtree(out, ignore_errors=True)  # only this script writes there
    out.mkdir(parents=True)
    code = run_cmd(command(case, rom, out, state, reads), runs / f"{case}.log", WAIT)
    log = out / "log.txt"
    text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
    warps = case not in STRESS and case not in flows()
    if code == 0 and warps and ("WARP " not in text or case not in (*SPRITES, *ENDINGS) and "GOAL " not in text):
        return 3  # the emulator ran but never came to the scene
    return code


def shots(case, folder, reads):
    """The shots of a case for its sheets, in the order they were taken."""
    if case in reads:
        order = re.findall(r"^BOX (\w+) frame (\d+)", (folder / "log.txt").read_text(encoding="utf-8"), re.M)
        # a stop a few frames after another, at the next byte: the demo's box is being cleared (F8 F7), it holds no text
        return [folder / f"box_{a}.png" for k, (a, n) in enumerate(order)
                if not k or int(a, 16) != int(order[k - 1][0], 16) + 1 or int(n) - int(order[k - 1][1]) > 12]
    if case.startswith(OPENING):
        return sorted(folder.glob("box_*.png"))[::6]
    every = sorted(folder.glob("f[0-9]*.png"))
    first = 4500 if case in STRESS else 0  # the route loads from a cold boot; the load screen comes after the main menu
    if case in AFTER:
        first = int(re.search(r"^GOAL \w+ frame (\d+)", (folder / "log.txt").read_text(encoding="utf-8"), re.M)[1])
    every = [f for f in every if int(f.stem[1:]) >= first]
    if case in ENDINGS:  # every word of it is on the sheets of the warps too: here the order and the changes of scene;
        # in the credits, from about frame 10600, a page stands for 440 frames
        every = [f for k, f in enumerate(every) if k % (4 if int(f.stem[1:]) < 10600 else 3) == 0]
    if case in flows():  # the opening and the how-to demos have cases of their own: one shot in ten is enough here
        log = re.findall(r"^SCENE (\w+) \w+ frame (\d+)", (folder / "log.txt").read_text(encoding="utf-8"), re.M)
        at = [[s for s, n in log if int(n) <= int(f.stem[1:])][-1] for f in every]
        every = [f for k, (f, s) in enumerate(zip(every, at)) if s not in ("1D", "21", "22") or k % 10 == 0]
    return every or [folder / "final.png"]


def group(cases, reads):
    """{sheet id: [cases]}: a sheet for each case that is read or played, three single screens to one of the others."""
    alone = [c for c in cases if c in reads or c.startswith(OPENING) or paced(c)]
    out = {c: [c] for c in alone}
    rest = sorted(c for c in cases if c not in alone)
    families = {}
    for c in rest:
        families.setdefault(c.split("_")[0], []).append(c)
    for name, members in families.items():
        for k in range(0, len(members), TILES[False]):
            part = members[k:k + TILES[False]]
            out[part[0] if len(members) <= TILES[False] else f"{name}_sheet{k // TILES[False] + 1}"] = part
    return out


def different(files, share, crop=None):
    """The shots that differ from the last one kept in more than this share of their pixels. A blank one is dropped."""
    x, y, w, h = map(int, crop.split(",")) if crop else (0, 0, 9999, 9999)
    kept, last = [], None
    for f in files:
        im = np.asarray(Image.open(f).convert("RGB")).astype(int)
        if (im == im[0, 0]).all():
            continue
        im = im[y:y + h, x:x + w]
        if last is None or im.shape != last.shape or (abs(im - last).max(axis=2) > 24).mean() > share:
            kept.append(f)
            last = im
    return kept or files[:1]


def sheet(job):
    """Write one case's sheets as <id>.png, <id>_2.png .."""
    name, files, out, box = job
    for old in [out / f"{name}.png", *out.glob(f"{name}_[0-9].png"), *out.glob(f"{name}_[0-9][0-9].png")]:
        old.unlink(missing_ok=True)
    files = [f for f in files if f.exists()]
    if not files:
        return f"{name}: no shots"
    if box or paced(name):  # two shots of the same box, or shots at a fixed pace
        files = different(files, 0.008 if box else 0.012, BOX if box else None)
    cmd = [sys.executable, "-X", "utf8", str(SHEET), *(f.relative_to(f.parents[1]).as_posix() for f in files), "--cols", "1", "--zoom", "2", "--max",
           str(TILES[box]), "--out", str(out / f"{name}.png")]
    cmd += ["--crop", BOX] if box else []
    r = subprocess.run(cmd, cwd=files[0].parents[1], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return f"{name}: {(r.stdout + r.stderr)[-300:]}" if r.returncode else None


def number(text_id):
    """A number for a text id, "8007A20C/3" (line 3 of a page) or "80076464:5" (entry 5 of a list): no address the game
    reads, because textcover.py's logs here hold what drawn.py saw on the screen."""
    base, _, n = re.sub("[/:]", " ", text_id).partition(" ")
    base = 0x10000000 + int(base[1:]) if base.startswith("w") else int(base, 16)
    return base * 64 + int(n or 0)


def seen(job):
    """(case, the text ids whose exact pixels are in one of the shots)."""
    case, files, lines, menus = job
    found = set()
    for f in files:
        if not f.exists():
            continue
        im = np.asarray(Image.open(f).convert("RGB"))
        if im.shape[1] != drawn.SCREEN_W:
            continue
        parts = drawn.text_parts(im)
        found |= {i for i, t in lines.items() if i not in found and drawn.has_line(parts, t, 256)}
        found |= {i for i, (t, bold, x, y) in menus.items() if i not in found
                  and drawn.has_phrase(im, t, bold, x, y, drawn.FRAMED if i == "w021" else 16)}
    return case, found


def off_centre(drawn_menus, shown):
    """Centred menu texts whose ink, at the place drawn.py saw it on the screen, is not in the middle of its box.
    (inkbox.py can't tell the letters from the photos behind them; drawn.py knows every pixel of a phrase.)"""
    bad = []
    for e in menus.load():
        if e["id"] in shown and e["place"] in ("center", "name"):
            text, bold, x, _ = drawn_menus[e["id"]]
            ink = np.flatnonzero((drawn.font.menu(text, bold) == drawn.font.FILL).any(axis=0))
            middle = x + (ink[0] + ink[-1] + 1) / 2
            want = screens.CENTER if e["place"] == "center" else e["x"]
            if abs(middle - want) > 1.5:
                bad.append(f"OFF CENTRE {e['id']} {text!r}: {middle - want:+.1f} px")
    return bad


def coverage(cases, runs, reads, rom):
    data = json.loads((ROOT / rom).with_suffix(".json").read_text(encoding="utf-8"))
    lines = {f"{p}/{r}": t for p, rows in data["pages"].items() for r, t in enumerate(rows) if t.strip()}
    (ROOT / "build/strings.tsv").write_text("".join(f"{i}\t{number(i):X}\n" for i in [*lines, *data["menus"]]),
                                            encoding="utf-8", newline="\n")
    first = {n: f"{p:08X}" for n, p in textproof.expected().items()}
    demos = set(data["pages"]) - set(first.values())  # no scene starts with these: the later pages of the demos
    opening = {e["id"] for e in story.load("01_opening")}
    eyes = b"".join((ROOT / f).read_bytes() for f in ("tools/debug/drawn.py", "tools/font.py"))
    jobs, found, keys = [], {c: set() for c in cases}, {}
    for c in cases:
        own = {first.get(c)} | (demos if c.startswith(DEMO) else opening if c.startswith(OPENING) else set())
        page = {i: t for i, t in lines.items() if i[:8] in own}
        words = {} if c in reads else data["menus"]
        d = QA / "cover" / c
        keys[c] = hashlib.sha1((runs / f"{c}.done").read_bytes() + json.dumps([page, words]).encode() + eyes).hexdigest()
        if current(d / "done", keys[c]):  # these shots were searched for these texts before
            back = {number(i): i for i in [*lines, *data["menus"]]}
            found[c] = {back[int(ln.split()[1], 16)] for ln in (d / "log.txt").read_text(encoding="utf-8").splitlines()}
            continue
        files = sorted((runs / c).glob("box_*.png")) if c.startswith(OPENING) else shots(c, runs / c, reads)
        for k in range(0, len(files), 12):
            jobs.append((c, files[k:k + 12], page, words))
    with ProcessPoolExecutor(6) as ex:
        for c, ids in ex.map(seen, jobs):
            found[c] |= ids
    for c, ids in found.items():
        d = QA / "cover" / c
        d.mkdir(parents=True, exist_ok=True)
        (d / "log.txt").write_text("".join(f"TEXT {number(i):X}\n" for i in sorted(ids)), encoding="utf-8", newline="\n")
        shutil.copyfile(ROOT / "build/strings.tsv", d / "strings.tsv")
        mark(d / "done", keys[c])
    shown = set().union(*found.values())
    print(f"tour: {len(shown)} of {len(lines) + len(data['menus'])} texts seen whole in these cases")
    return off_centre(data["menus"], shown)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jp", action="store_true")
    ap.add_argument("--only", default=".")
    ap.add_argument("--rom", default="build/haunted_en.cue")
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--sheets", action="store_true")
    ap.add_argument("--check", action="store_true", help="only look for the texts in the shots there are; every case has "
                    "to be there, finished on this build")
    a = ap.parse_args()
    rom = ROM.with_suffix(".cue").relative_to(ROOT).as_posix() if a.jp else a.rom
    runs = QA / "run" / ("jp" if a.jp else Path(rom).stem)
    runs.mkdir(parents=True, exist_ok=True)
    reads = typed()
    every = [*names(), *flows(), *STRESS, *AFTER, *ENDINGS, *WHOLE, *SPRITES]
    cases = [c for c in every if re.search(a.only, c)]
    failed = {}
    digest = sha1((ROOT / rom).with_suffix(".bin"))
    scripts = hashlib.sha1(b"".join((ROOT / f).read_bytes() for f in LUA)).hexdigest()

    def key(c):
        cmd = " ".join(command(c, rom, "", "", reads)[4:])
        route = (steps(flows()[c]) if c in flows() else "") + (FLOW.read_text(encoding="utf-8") if "flow.lua" in cmd else "")
        return hashlib.sha1(f"{digest} {scripts} {cmd} {route}".encode()).hexdigest()

    if a.check:
        failed = {c: "not finished on this build" for c in cases if not current(runs / f"{c}.done", key(c))}
    elif not a.sheets:
        (QA / "cards").mkdir(parents=True, exist_ok=True)
        for name, slots in STRESS.items():
            (QA / f"cards/{name}.mcd").write_bytes(save.make(save.BASE.read_bytes(), slots))
        state = boot(rom, digest)
        result = run_pool(cases, lambda c: play(c, rom, runs, state, reads), workers=a.jobs, key=key,
                          marker=lambda c: runs / f"{c}.done",
                          cost=lambda c: 9 if c.startswith((DEMO, "flow_")) else 3 if c in reads or c in STRESS else 1)
        failed = {c: r for c, r in result.items() if r not in ("ok", "skipped")}
        print(f"tour: {rom} sha1 {digest[:10]}: {len(cases)} cases, {sum(r == 'skipped' for r in result.values())} already "
              f"done, {len(failed)} failed")
    out = QA / ("tour_jp" if a.jp else "tour")
    out.mkdir(parents=True, exist_ok=True)
    if a.only == "." and not a.check:
        for old in out.glob("*.png"):  # all are written anew; this drops the sheets of cases that are gone
            old.unlink()
    jobs = []
    for name, members in {} if a.check else group(every, reads).items():
        if set(members) & set(cases):
            jobs.append((name, [f for c in members for f in shots(c, runs / c, reads)] if all((runs / c).exists() for c in members)
                         else [], out, members[0] in reads))
    with ProcessPoolExecutor(8) as ex:
        bad = [e for e in ex.map(sheet, jobs) if e]
    print(f"tour: {len(list(out.glob('*.png')))} sheets in {out.relative_to(ROOT).as_posix()}")
    bad = [f"SHEET {e}" for e in bad]
    if not a.jp:
        bad += coverage([c for c in cases if c not in failed and (runs / c).exists()], runs, reads, rom)
    for c, r in failed.items():
        print("FAILED", c, r)
    for e in bad:
        print(e)
    return 1 if failed or bad else 0


if __name__ == "__main__":
    sys.exit(main())
