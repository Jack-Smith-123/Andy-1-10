# LAB-PATCH-FCLIP2 v1 - ushnoj klass v otchet, svoe pole -> label_src.
import hashlib, json, os, py_compile, shutil, sys
TARGET = "tools/fclip.py"
BACKUP = TARGET + ".pre_fclip2"
TMP = TARGET + ".fclip2.tmp"
PYC = "/tmp/lab_fclip2_check.pyc"
MARK = "# LAB-FCLIP-FIX2"
PRE = "4cea6f82e9992807b97e7495462da94b4147e0c50efee0a1b2b83b31f749732c"
LABELS = os.path.expanduser("~/Apps/Andy-8/report/foreign_labels.json")
o1 = ['    labels = {}']
n1 = ['    ' + MARK, '    labels = {}']
o2 = ['            assert "file" in r and "step" in r and "kind" in r, "LABELS SCHEMA BAD"']
n2 = ['            assert "file" in r and "step" in r and "kind" in r and "label" in r, "LABELS SCHEMA BAD"',
      '            assert isinstance(r["step"], int), "LABELS STEP NOT INT"']
o3 = ['            labels[r["file"]] = (r["step"], r["kind"])']
n3 = ['            labels[r["file"]] = (r["step"], r["kind"], r["label"])']
o4 = ['        step, kind = labels[f] if hit else (0, "?")',
      '        rec.update(idx=i, step=step, kind=kind, label=("ears" if hit else "none"))']
n4 = ['        step, kind, ear = labels[f] if hit else (0, "?", "?")',
      '        rec.update(idx=i, step=step, kind=kind, label=ear, label_src=("ears" if hit else "none"))']
o5 = ['    print("LABELS ears=%d none=%d" % (sum(1 for r in rows if r["label"] == "ears"), sum(1 for r in rows if r["label"] == "none")))']
n5 = ['    print("LABELS ears=%d none=%d" % (sum(1 for r in rows if r["label_src"] == "ears"), sum(1 for r in rows if r["label_src"] == "none")))',
      '    print("EAR " + " ".join("%s=%d" % (k, sum(1 for r in rows if r["label"] == k)) for k in ("b", "c", "r", "o", "?")))']
EDITS = [("\n".join(o) + "\n", "\n".join(n) + "\n") for o, n in [(o1,n1),(o2,n2),(o3,n3),(o4,n4),(o5,n5)]]
def sha(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()
def main():
    if not os.path.isfile(TARGET):
        print("FCLIP2_FAIL net fajla"); return 1
    with open(TARGET, "r", encoding="utf-8") as fh:
        code = fh.read()
    if MARK in code:
        print("FCLIP2_REFUSE marker uzhe est, povtor otkazyvaet"); return 1
    h = sha(TARGET)
    if h != PRE:
        print("FCLIP2_FAIL hash ne tot: %s" % h); return 1
    for i, (o, n) in enumerate(EDITS, 1):
        if code.count(o) != 1:
            print("FCLIP2_FAIL jakor %d vstrechaetsya %d raz" % (i, code.count(o))); return 1
    for tok in ("label_src", "isinstance"):
        if tok in code:
            print("FCLIP2_FAIL uzhe est: %s" % tok); return 1
    if not os.path.isfile(LABELS):
        print("FCLIP2_FAIL net fajla metok"); return 1
    with open(LABELS) as fh:
        lab = json.load(fh)
    if not isinstance(lab, list) or not lab:
        print("FCLIP2_FAIL metki ne spisok"); return 1
    for r in lab:
        for k in ("file", "step", "kind", "label"):
            if k not in r:
                print("FCLIP2_FAIL net kljucha %s" % k); return 1
        if not isinstance(r["step"], int):
            print("FCLIP2_FAIL step ne int"); return 1
    print("LABELS_OK %d zapisej, 4 kljucha, step int" % len(lab))
    print("gvardy OK: hash %s, 5 jakorej po 1" % h[:8])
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
        print("FCLIP2_FAIL compile, fclip NE tronut"); print(str(e)); return 1
    os.replace(TMP, TARGET)
    print("COMPILE_OK")
    with open(TARGET, "r", encoding="utf-8") as fh:
        fin = fh.read()
    back = fin
    for o, n in reversed(EDITS):
        back = back.replace(n, o, 1)
    assert back == code, "izmeneno chto-to krome pjati mest"
    assert fin.count(MARK) == 1
    assert fin.count("# LAB-FCLIP-FIX1") == 1
    assert fin.count("label_src") == 3
    assert fin.count('"label" in r') == 1
    assert fin.count("isinstance") == 1
    assert fin.count("step_map") == 0
    assert fin.count("foreign_clips.json") == 0
    print("strok %d, bajt %d" % (len(fin.splitlines()), os.path.getsize(TARGET)))
    print("sha256 %s" % sha(TARGET))
    print("bekap sha256 %s" % sha(BACKUP))
    print("FCLIP2_OK")
    return 0
if __name__ == "__main__":
    sys.exit(main())
