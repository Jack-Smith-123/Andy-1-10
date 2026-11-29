"""Таблица наборов: галочки учёта прямо в колонке, сортировка, выделение."""
from data.helpers import ftime
from ui.widgets import table

COLS = ("учёт", "набор", "создан", "класс", "кадров", "размер", "нулей",
        "доля", "нырков", "серия", "белое", "красн", "яркROI", "вердикт")
W = {"учёт": 58, "набор": 140, "создан": 82, "класс": 46, "кадров": 50,
     "размер": 68, "нулей": 44, "доля": 46, "нырков": 52, "серия": 44,
     "белое": 48, "красн": 52, "яркROI": 74, "вердикт": 170}
YES, NO, SOME = "[x]", "[ ]", "[-]"


class SetsTable:
    def __init__(self, parent, ctx, on_change=None):
        self.ctx = ctx
        self.on_change = on_change
        self.groups = []
        self.order = []
        self.use_map = {}
        self.sort, self.rev = "создан", False
        self.tv = table(parent, COLS, W, height=18)
        self.tv.bind("<Button-1>", self.click, add="+")
        self.tv.bind("<Double-1>", self.dbl, add="+")
        self.tv.bind("<space>", self.space)
        self.tv.bind("<<TreeviewSelect>>", lambda e: self.ping())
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
                "создан": g["born"], "класс": g["cls"], "кадров": s["n"],
                "размер": g["size"], "нулей": s["zeros"], "доля": s["frac"],
                "нырков": s["dives"], "серия": s["maxrun"],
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
        for c in COLS:
            if c == "учёт":
                self.tv.heading(c, text=self.mark() + " все", command=self.toggle_all)
                continue
            mk = (" ▼" if self.rev else " ▲") if c == self.sort else ""
            self.tv.heading(c, text=c + mk, command=lambda cc=c: self.sort_by(cc))
        for i in self.order:
            g = self.groups[i]
            s = g["st"]
            self.tv.insert("", "end", values=(
                YES if g["use"] else NO, g["name"], ftime(g["born"]), g["cls"],
                s["n"], g["size"], s["zeros"], s["frac"], s["dives"], s["maxrun"],
                g["white_all"], g["red_max"], g["rspan"], g["verdict"]),
                tags=("off" if not g["use"] else g["tag"],))

    def row_group(self, item):
        try:
            return self.groups[self.order[self.tv.index(item)]]
        except Exception:
            return None

    def click(self, e):
        if self.tv.identify_region(e.x, e.y) != "cell":
            return None
        if self.tv.identify_column(e.x) != "#1":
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
