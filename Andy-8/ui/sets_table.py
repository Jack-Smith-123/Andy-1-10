"""Таблица наборов: учёт, сортировка, выделение, выбор колонок."""
from data.helpers import ftime
from ui import tokens
from ui.widgets import table

ALL = ("учёт", "набор", "группа", "создан", "класс", "кадров", "размер", "нулей",
       "доля", "нырков", "серия", "белое", "красн", "яркROI", "вердикт")
W = {"учёт": 52, "набор": 128, "группа": 66, "создан": 82, "класс": 46, "кадров": 50,
     "размер": 68, "нулей": 44, "доля": 46, "нырков": 52, "серия": 44,
     "белое": 48, "красн": 52, "яркROI": 74, "вердикт": 150}
CW = {"учёт": 50, "набор": 108, "группа": 62, "создан": 76, "класс": 42, "кадров": 44,
      "размер": 60, "нулей": 40, "доля": 42, "нырков": 44, "серия": 38,
      "белое": 42, "красн": 46, "яркROI": 64, "вердикт": 126}
DEFAULT = ("учёт", "набор", "группа", "класс", "кадров", "нулей", "доля",
           "нырков", "серия", "вердикт")
YES, NO, SOME = "[x]", "[ ]", "[-]"


class SetsTable:
    def __init__(self, parent, ctx, on_change=None):
        self.ctx = ctx
        self.on_change = on_change
        self.groups, self.order, self.use_map = [], [], {}
        self.sort, self.rev = "создан", False
        self.compact = True
        self.tv = table(parent, ALL, W, height=18)
        self.tv.bind("<Button-1>", self.click, add="+")
        self.tv.bind("<Double-1>", self.dbl, add="+")
        self.tv.bind("<space>", self.space)
        self.tv.bind("<<TreeviewSelect>>", lambda e: self.ping())
        self.set_compact(True)

    def wanted(self):
        cur = self.ctx.cfg.setdefault("table", {}).get("compact")
        cur = [c for c in (cur or DEFAULT) if c in ALL]
        return tuple(c for c in ALL if c in cur) or DEFAULT

    def set_compact(self, on):
        self.compact = bool(on)
        if self.compact:
            self.tv.configure(displaycolumns=self.wanted())
            for c in ALL:
                self.tv.column(c, width=int(CW[c] * tokens.SCALE))
        else:
            self.tv.configure(displaycolumns="#all")
            for c in ALL:
                self.tv.column(c, width=int(W[c] * tokens.SCALE))
        self.fill()

    def ping(self):
        if self.on_change:
            self.on_change()

    def load(self, groups):
        self.groups = groups
        self.fill()

    def val(self, g, col):
        s = g["st"]
        return {"учёт": 0 if g["use"] else 1, "набор": g["name"].lower(),
                "группа": g.get("group", "—"), "создан": g["born"], "класс": g["cls"],
                "кадров": s["n"], "размер": g["size"], "нулей": s["zeros"],
                "доля": s["frac"], "нырков": s["dives"], "серия": s["maxrun"],
                "белое": g["white_all"], "красн": g["red_max"],
                "яркROI": g["rhi"], "вердикт": g["verdict"]}[col]

    def sort_by(self, col):
        if self.sort == col:
            self.rev = not self.rev
        else:
            self.sort, self.rev = col, False
        self.fill()

    def mark(self):
        if not self.groups:
            return NO
        n = sum(1 for g in self.groups if g["use"])
        return YES if n == len(self.groups) else (NO if n == 0 else SOME)

    def fill(self):
        self.tv.delete(*self.tv.get_children())
        self.order = list(range(len(self.groups)))
        try:
            self.order.sort(key=lambda i: self.val(self.groups[i], self.sort),
                            reverse=self.rev)
        except Exception:
            pass
        vis = self.wanted() if self.compact else ALL
        for c in ALL:
            if c == "учёт":
                self.tv.heading(c, text=self.mark() + " все", command=self.toggle_all)
                continue
            mk = (" ▼" if self.rev else " ▲") if c == self.sort else ""
            self.tv.heading(c, text=c + mk, command=lambda cc=c: self.sort_by(cc))
        for i in self.order:
            g = self.groups[i]
            row = tuple(self.cell(g, c) for c in ALL)
            self.tv.insert("", "end", values=row,
                          tags=("off" if not g["use"] else g["tag"],))

    def cell(self, g, c):
        if c == "учёт":
            return YES if g["use"] else NO
        if c == "создан":
            return ftime(g["born"])
        if c == "яркROI":
            return g["rspan"]
        return self.val(g, c)

    def row_group(self, item):
        try:
            return self.groups[self.order[self.tv.index(item)]]
        except Exception:
            return None

    def click(self, e):
        if self.tv.identify_region(e.x, e.y) != "cell":
            return None
        cols = self.tv.cget("displaycolumns")
        first = ALL[0] if cols == "#all" else (cols[0] if cols else ALL[0])
        if self.tv.identify_column(e.x) != "#1" or first != "учёт":
            return None
        g = self.row_group(self.tv.identify_row(e.y))
        if g is not None:
            self.set_use([g], not g["use"])
        return "break"

    def dbl(self, e):
        if self.tv.identify_region(e.x, e.y) != "cell":
            return None
        if self.tv.identify_column(e.x) == "#1":
            return "break"
        self.flip()
        return "break"

    def space(self, e):
        self.flip()
        return "break"

    def flip(self):
        sel = self.selected()
        if sel:
            self.set_use(sel, not all(g["use"] for g in sel))

    def selected(self):
        out = []
        for item in self.tv.selection():
            g = self.row_group(item)
            if g is not None:
                out.append(g)
        return out

    def set_use(self, groups, value):
        hit = {id(g) for g in groups}
        for g in groups:
            g["use"] = bool(value)
            self.use_map[g["key"]] = g["use"]
        for item in self.tv.get_children():
            g = self.row_group(item)
            if g is not None and id(g) in hit:
                self.tv.set(item, "учёт", YES if g["use"] else NO)
                self.tv.item(item, tags=("off" if not g["use"] else g["tag"],))
        self.tv.heading("учёт", text=self.mark() + " все")
        self.ping()

    def toggle_all(self):
        self.set_use(self.groups, not all(g["use"] for g in self.groups))
