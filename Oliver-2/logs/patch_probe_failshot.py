import re
p = "tools/cycle_live.py"
src = open(p, encoding="utf-8").read()
if "PROBE-FAIL-SHOT v13" in src:
    print("уже пропатчено — пропускаю"); raise SystemExit(0)
m = re.search(r'^([ \t]*)say\("полоса не появилась — перезаброс"\)[ \t]*$', src, re.M)
assert m, "якорь промаха PROBE не найден"
i = m.group(1)
L = [i + 'try:  # PROBE-FAIL-SHOT v13',
     i + '    import os as _fo',
     i + '    _fd = _fo.path.join(getattr(config, "ROOT", "."), "logs", "probe")',
     i + '    _fo.makedirs(_fd, exist_ok=True)',
     i + '    _pf.save(_fo.path.join(_fd, "fail_s%d.png" % stat["strikes"]))',
     i + '    say("PROBE-кадр сохранён: logs/probe/fail_s%d.png" % stat["strikes"])',
     i + 'except Exception as _fe:',
     i + '    say("PROBE-кадр не сохранён: %s" % _fe)']
src = src[:m.start()] + "\n".join(L) + "\n" + src[m.start():]
assert "PROBE-FAIL-SHOT v13" in src
open(p, "w", encoding="utf-8").write(src)
print("✅ PROBE-FAIL-SHOT v13: кадр промаха сохраняется")
