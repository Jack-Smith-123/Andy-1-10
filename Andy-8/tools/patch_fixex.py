# LAB-PATCH-FIXEX v1 — одна строка roi_editor.py:534, from_frac_ex -> from_frac.
import hashlib
import os
import py_compile
import shutil
import sys

EDITOR = "tools/roi_editor.py"
SHAPES = "tools/roi_shapes.py"
BACKUP = EDITOR + ".pre_fixex"
TMP = EDITOR + ".fixex.tmp"
PYC = "/tmp/lab_fixex_check.pyc"
MARK = "# LAB-ROI-FIX-EX1"
PRE = "83c127ecc3c5e90e0df470837b6b35616e5255894085975ef76d4afe8efa713b"
OLD = "            box, shape = rs.from_frac_ex(f, w, h)"
NEW = "            " + MARK + "\n            box, shape = rs.from_frac(f, w, h)"


def sha(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def main():
    if not os.path.isfile(EDITOR) or not os.path.isfile(SHAPES):
        print("FIXEX_FAIL нет файла")
        return 1
    with open(EDITOR, "r", encoding="utf-8") as fh:
        code = fh.read()
    with open(SHAPES, "r", encoding="utf-8") as fh:
        mod = fh.read()
    if MARK in code:
        print("FIXEX_REFUSE маркер уже есть, повтор отказывает")
        return 1
    h = sha(EDITOR)
    if h != PRE:
        print("FIXEX_FAIL хеш не тот: %s" % h)
        return 1
    if code.count(OLD) != 1:
        print("FIXEX_FAIL якорей %d, жду 1" % code.count(OLD))
        return 1
    if "def from_frac(" not in mod or "def from_frac_ex(" in mod:
        print("FIXEX_FAIL API модуля не v1")
        return 1
    print("гварды OK: хеш %s, якорь 1, модуль v1" % h[:8])
    shutil.copyfile(EDITOR, BACKUP)
    print("бекап: %s" % BACKUP)
    new = code.replace(OLD, NEW, 1)
    with open(TMP, "w", encoding="utf-8") as fh:
        fh.write(new)
    try:
        py_compile.compile(TMP, cfile=PYC, doraise=True)
    except Exception as e:
        os.remove(TMP)
        print("FIXEX_FAIL compile, редактор НЕ тронут")
        print(str(e))
        return 1
    os.replace(TMP, EDITOR)
    print("COMPILE_OK")
    with open(EDITOR, "r", encoding="utf-8") as fh:
        fin = fh.read()
    assert fin.count(MARK) == 1, "маркер"
    assert fin.count("from_frac_ex") == 0, "старое имя осталось"
    assert fin.count("rs.from_frac(") == 1, "новое имя"
    assert fin.replace(NEW, OLD, 1) == code, "изменено не только это"
    print("строк %d, байт %d" % (len(fin.splitlines()), os.path.getsize(EDITOR)))
    print("sha256 %s" % sha(EDITOR))
    print("бекап sha256 %s" % sha(BACKUP))
    print("FIXEX_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
