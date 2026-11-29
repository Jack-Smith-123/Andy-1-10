"""Палитры. Все токены обязательны — иначе интерфейс развалится."""

THEMES = {
    "andy": {
        "title": "Andy · исходная",
        "bg": "#161c1f", "panel": "#1c2429", "surf": "#232d33", "line": "#2e3a41",
        "sel": "#2b3a45", "fg": "#c3cdd2", "muted": "#7d8c94",
        "sage": "#8fbcae", "blue": "#9dbedd", "clay": "#d59a92",
        "sand": "#d4b98a", "moss": "#a3c295",
        "sage_bg": "#24322d", "blue_bg": "#232e38",
        "clay_bg": "#33272a", "sand_bg": "#332e24",
    },
    "night": {
        "title": "Ночь · сине-чёрная",
        "bg": "#0f141c", "panel": "#151c26", "surf": "#1d2733", "line": "#2a3644",
        "sel": "#24384f", "fg": "#cdd6e0", "muted": "#7f8fa3",
        "sage": "#86bfa8", "blue": "#93b8e8", "clay": "#e0938f",
        "sand": "#d8bd85", "moss": "#9ec98f",
        "sage_bg": "#1c3129", "blue_bg": "#1b2b40",
        "clay_bg": "#35222a", "sand_bg": "#322c20",
    },
    "moss": {
        "title": "Мох · зелёная",
        "bg": "#141a16", "panel": "#1a231c", "surf": "#222d24", "line": "#2d3b30",
        "sel": "#2c4034", "fg": "#c8d2c6", "muted": "#82907f",
        "sage": "#96c4a4", "blue": "#9cbfd4", "clay": "#d69a8e",
        "sand": "#d3bb8c", "moss": "#a8c98f",
        "sage_bg": "#22322a", "blue_bg": "#21303a",
        "clay_bg": "#33272a", "sand_bg": "#31301f",
    },
    "clay": {
        "title": "Глина · тёплая",
        "bg": "#1b1614", "panel": "#241d1a", "surf": "#2e2521", "line": "#3b302a",
        "sel": "#43342c", "fg": "#d6cbc4", "muted": "#97867c",
        "sage": "#9dbca2", "blue": "#a3b8cc", "clay": "#e0a08e",
        "sand": "#dcb87f", "moss": "#b0c28d",
        "sage_bg": "#26302a", "blue_bg": "#262d38",
        "clay_bg": "#3a2822", "sand_bg": "#382e1f",
    },
    "contrast": {
        "title": "Контраст · ярче текст",
        "bg": "#0b0d0e", "panel": "#14181a", "surf": "#1e2427", "line": "#38444a",
        "sel": "#2f4657", "fg": "#e8eef0", "muted": "#a4b2b8",
        "sage": "#a8e0c0", "blue": "#a8d0f5", "clay": "#f0a89c",
        "sand": "#ecd08a", "moss": "#b8e0a0",
        "sage_bg": "#1e3a2c", "blue_bg": "#1c3348",
        "clay_bg": "#40282a", "sand_bg": "#3d3520",
    },
}
ORDER = ["andy", "night", "moss", "clay", "contrast"]
SWATCH = ("bg", "surf", "fg", "sage", "clay")
