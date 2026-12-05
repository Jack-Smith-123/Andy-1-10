# LAB-PATCH-SHAPEUI v1 — переключатель формы (кнопка + клавиша E) в roi_editor.py.
import hashlib
import os
import py_compile
import shutil
import sys

EDITOR = "tools/roi_editor.py"
BACKUP = EDITOR + ".pre_shapeui"
TMP = EDITOR + ".shapeui.tmp"
PYC = "/tmp/lab_shapeui_check.pyc"
MARK = "# LAB-ROI-SHAPE-UI1"
PRE = "b87df055105ecfba0d77d56ed4338b0e847ef614ed7bbbf137d338a72b926373"

o1 = '        self.jsonpath = jsonpath\n'
n1 = o1 + '        # LAB-ROI-SHAPE-UI1\n        self.shape = "rect"\n'

o2 = 'self.on_template).pack(side="left", padx=2)\n'
n2 = o2 + '        srow = tk.Frame(self.root, bg=BG); srow.pack(fill="x", padx=6, pady=(0, 2))\n'
n2 += '        self.btn_shape = self._btn(srow, "shape: rect (E)", self.t_shape)\n'
n2 += '        self.btn_shape.pack(side="left", padx=2)\n'

o3 = '        self.root.bind("<Escape>", lambda e: (setattr(self, "sel", None), self._redraw()))\n'
n3 = o3 + '        self.root.bind("<Key-e>", lambda e: (not g(e)) and self.t_shape())\n'

o4 = '    def on_press(self, e):\n'
n4 = '    def t_shape(self):\n'
n4 += '        self.shape = "ellipse" if self.shape == "rect" else "rect"\n'
n4 += '        ell = self.shape == "ellipse"\n'
n4 += '        self.btn_shape.config(text=("shape: ellipse (E)" if ell else "shape: rect (E)"),\n'
n4 += '                              bg=(GOLD if ell else PANEL), fg=(BG if ell else INK))\n'
n4 += '        self.say("new shape: " + self.shape)\n'
n4 += '\n'
n4 += o4

o5 = '        self.rects.append({"name": self._new_name(), "px": norm_rect(x, y, x, y),\n'
o5 += '                           "color": color_for(self.en_prefix.get() or "roi")})\n'
n5 = '        self.rects.append({"name": self._new_name(), "px": norm_rect(x, y, x, y),\n'
n5 += '                           "shape": self.shape,\n'
n5 += '                           "color": color_for(self.en_prefix.get() or "roi")})\n'

EDITS = [(o1, n1), (o2, n2), (o3, n3), (o4, n4), (o5, n5)]


def sha(p):
    with open(p, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def main():
    if not os.path.isfile(EDITOR):
        print("SHAPEUI_FAIL нет файла")
        return 1
    with open(EDITOR, "r", encoding="utf-8") as fh:
        code = fh.read()
    if MARK in code:
        print("SHAPEUI_REFUSE маркер уже есть, повтор отказывает")
        return 1
    h = sha(EDITOR)
    if h != PRE:
        print("SHAPEUI_FAIL хеш не тот: %s" % h)
        return 1
    for i, (o, n) in enumerate(EDITS, 1):
        if code.count(o) != 1:
            print("SHAPEUI_FAIL якорь %d встречается %d раз" % (i, code.count(o)))
            return 1
    for tok in ("def t_shape", "self.shape", "<Key-e>"):
        if tok in code:
            print("SHAPEUI_FAIL уже есть: %s" % tok)
            return 1
    print("гварды OK: хеш %s, 5 якорей по 1" % h[:8])
    shutil.copyfile(EDITOR, BACKUP)
    new = code
    for o, n in EDITS:
        new = new.replace(o, n, 1)
    with open(TMP, "w", encoding="utf-8") as fh:
        fh.write(new)
    try:
        py_compile.compile(TMP, cfile=PYC, doraise=True)
    except Exception as e:
        os.remove(TMP)
        print("SHAPEUI_FAIL compile, редактор НЕ тронут")
        print(str(e))
        return 1
    os.replace(TMP, EDITOR)
    print("COMPILE_OK")
    with open(EDITOR, "r", encoding="utf-8") as fh:
        fin = fh.read()
    back = fin
    for o, n in reversed(EDITS):
        back = back.replace(n, o, 1)
    assert back == code, "изменено что-то кроме пяти мест"
    assert fin.count(MARK) == 1
    assert fin.count("def t_shape(self):") == 1
    assert fin.count("self.btn_shape") == 3
    assert fin.count("<Key-e>") == 1
    assert fin.count('"shape": self.shape,') == 1
    assert fin.count("self.shape") == 6
    print("строк %d, байт %d" % (len(fin.splitlines()), os.path.getsize(EDITOR)))
    print("sha256 %s" % sha(EDITOR))
    print("бекап sha256 %s" % sha(BACKUP))
    print("SHAPEUI_OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
