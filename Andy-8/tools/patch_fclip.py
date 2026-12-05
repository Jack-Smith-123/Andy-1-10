# LAB-PATCH-FCLIP v1 - metki po imeni fajla + imya otchyota po papke.
import hashlib, json, os, py_compile, shutil, sys
TARGET = "tools/fclip.py"
BACKUP = TARGET + ".pre_fclipfix"
TMP = TARGET + ".fclipfix.tmp"
PYC = "/tmp/lab_fclipfix_check.pyc"
MARK = "# LAB-FCLIP-FIX1"
PRE = "94affc867d5db329e5b3a7d783dccbf034134f6c42286766cc1e2090a55043a7"
LABELS = os.path.expanduser("~/Apps/Andy-8/report/foreign_labels.json")
o1 = [
'    step_map = {1:2, 2:2, 3:2, 4:2, 5:2, 6:2, 7:6, 8:6, 9:6, 10:7, 11:7, 12:7}',
'    kind_map = {2:"cast", 6:"cast", 7:"wait"}',
]
n1 = [
'    ' + MARK,
'    lab_path = os.path.expanduser("~/Apps/Andy-8/report/foreign_labels.json")',
'    labels = {}',
'    if os.path.isfile(lab_path):',
'        with open(lab_path) as fh:',
'            lab_rows = json.load(fh)',
'        for r in lab_rows:',
'            assert "file" in r and "step" in r and "kind" in r, "LABELS SCHEMA BAD"',
'            labels[r["file"]] = (r["step"], r["kind"])',
'        print("LABELS_FILE %s (%d)" % (os.path.basename(lab_path), len(labels)))',
'    else:',
'        print("LABELS_FILE_MISSING %s" % lab_path)',
]
o2 = [
'        step = step_map.get(i, 0)',
'        kind = kind_map.get(step, "?")',
'        rec.update(idx=i, step=step, kind=kind)',
]
n2 = [
'        hit = f in labels',
'        step, kind = labels[f] if hit else (0, "?")',
'        rec.update(idx=i, step=step, kind=kind, label=("ears" if hit else "none"))',
]
o3 = ['    dst = os.path.join(out, "foreign_clips.json")']
n3 = [
'    tag = os.path.basename(os.path.normpath(d))',
'    dst = os.path.join(out, "fclip_%s.json" % tag)',
'    if os.path.isfile(dst):',
'        os.replace(dst, dst + ".prev")',
'        print("PREV_SAVED %s" % os.path.basename(dst + ".prev"))',
]
o4 = ['    print("FCLIP_OK")']
n4 = [
'    print("LABELS ears=%d none=%d" % (sum(1 for r in rows if r["label"] == "ears"), sum(1 for r in rows if r["label"] == "none")))',
'    print("FCLIP_OK")',
]
EDITS = [("\n".join(o) + "\n", "\n".join(n) + "\n") for o, n in [(o1,n1),(o2,n2),(o3,n3),(o4,n4)]]
def sha(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()
def main():
    if not os.path.isfile(TARGET):
        print("FCLIPFIX_FAIL net fajla"); return 1
    with open(TARGET, "r", encoding="utf-8") as fh:
        code = fh.read()
    if MARK in code:
        print("FCLIPFIX_REFUSE marker uzhe est, povtor otkazyvaet"); return 1
    h = sha(TARGET)
    if h != PRE:
        print("FCLIPFIX_FAIL hash ne tot: %s" % h); return 1
    for i, (o, n) in enumerate(EDITS, 1):
        if code.count(o) != 1:
            print("FCLIPFIX_FAIL jakor %d vstrechaetsya %d raz" % (i, code.count(o))); return 1
    for tok in ("labels[", "fclip_%s.json"):
        if tok in code:
            print("FCLIPFIX_FAIL uzhe est: %s" % tok); return 1
    if not os.path.isfile(LABELS):
        print("FCLIPFIX_FAIL net fajla metok"); return 1
    with open(LABELS) as fh:
        lab = json.load(fh)
    if not isinstance(lab, list) or not lab:
        print("FCLIPFIX_FAIL metki ne spisok"); return 1
    for r in lab:
        if not ("file" in r and "step" in r and "kind" in r):
            print("FCLIPFIX_FAIL shema metok"); return 1
    print("LABELS_OK %d zapisej" % len(lab))
    print("gvardy OK: hash %s, 4 jakorya po 1" % h[:8])
    shutil.copyfile(TARGET, BACKUP)
    new = code
    for o, n in EDITS:
        new = new.replace(o, n, 1)
    with open(TMP, "w", encoding="utf-8") as fh:
        fh.write(new)
    try:
        py_compile.compile(TMP, cfile=PYC, doraise=True)
    except Exception as e:
        os.remove(TMP)
        print("FCLIPFIX_FAIL compile, fclip NE tronut"); print(str(e)); return 1
    os.replace(TMP, TARGET)
    print("COMPILE_OK")
    with open(TARGET, "r", encoding="utf-8") as fh:
        fin = fh.read()
    back = fin
    for o, n in reversed(EDITS):
        back = back.replace(n, o, 1)
    assert back == code, "izmeneno chto-to krome chetyryoh mest"
    assert fin.count(MARK) == 1
    assert fin.count("step_map") == 0
    assert fin.count("kind_map") == 0
    assert fin.count("foreign_clips.json") == 0
    assert fin.count("fclip_%s.json") == 1
    assert fin.count("labels[f]") == 1
    assert fin.count('print("FCLIP_OK")') == 1
    print("strok %d, bajt %d" % (len(fin.splitlines()), os.path.getsize(TARGET)))
    print("sha256 %s" % sha(TARGET))
    print("bekap sha256 %s" % sha(BACKUP))
    print("FCLIPFIX_OK")
    return 0
if __name__ == "__main__":
    sys.exit(main())
