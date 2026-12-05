# ANDY-LISTEN v1 — проигрывает 12 foreign-клипов, принимает метки. Чужое ТОЛЬКО ЧИТАЕТ.
import json, os, subprocess, sys
SRC = os.path.expanduser("~/Apps/Oliver-2/sounds/foreign")
REPORT = os.path.expanduser("~/Apps/Andy-8/report")
CLIPS_JSON = os.path.join(REPORT, "foreign_clips.json")
LABELS_JSON = os.path.join(REPORT, "foreign_labels.json")
def main():
    if not os.path.isdir(SRC):
        print("LISTEN_FAIL нет папки: %s" % SRC); return 1
    wavs = sorted([f for f in os.listdir(SRC) if f.endswith(".wav")])
    if not wavs:
        print("LISTEN_FAIL нет WAV в %s" % SRC); return 1
    clips = []
    if os.path.isfile(CLIPS_JSON):
        clips = json.load(open(CLIPS_JSON)).get("rows", [])
    print("=== ANDY-LISTEN v1 | %d клипов ===" % len(wavs))
    print("Метки: b=клёв c=заброс r=сматывание o=другое q=выход")
    print()
    labels = []
    for i, f in enumerate(wavs, 1):
        path = os.path.join(SRC, f)
        info = next((c for c in clips if c.get("file") == f), {})
        step = info.get("step", "?"); kind = info.get("kind", "?")
        span = info.get("span", "?"); biggap = info.get("biggap", "?")
        print("%2d. %s  (шаг %s, %s, span %s, biggap %s)" % (i, f, step, kind, span, biggap))
        try:
            subprocess.run(["paplay", path], check=False, timeout=10)
        except Exception as e:
            print("  paplay ошибка: %s" % e)
        while True:
            try:
                key = input("  метка? ").strip().lower()
            except EOFError:
                key = "q"
            if key in ("b", "c", "r", "o"):
                labels.append(dict(file=f, step=step, kind=kind, label=key))
                print("  -> %s" % {"b":"клёв","c":"заброс","r":"сматывание","o":"другое"}[key])
                break
            elif key == "q":
                print("выход"); break
            else:
                print("  b/c/r/o/q?")
        if key == "q": break
    os.makedirs(REPORT, exist_ok=True)
    json.dump(labels, open(LABELS_JSON, "w"), ensure_ascii=False, indent=1)
    print()
    print("=== ИТОГ ===")
    print("файл                    шаг kind  метка")
    for r in labels:
        print("%-24s %3s %-5s %s" % (r["file"], r["step"], r["kind"], r["label"]))
    print("сохранено: %s" % LABELS_JSON)
    print("LISTEN_OK")
    return 0
if __name__ == "__main__":
    sys.exit(main())
