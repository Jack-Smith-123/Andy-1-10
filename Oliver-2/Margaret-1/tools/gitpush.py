# MARGARET-GITPUSH v1
"""Obnovlenie TOLKO zony Margaret-1 v repo Andy-1-10 cherez zerkalo ~/Apps/M1-upload.
Po umolchaniyu PREVIEW: fetch+rsync+strazhi, NICHEGO ne kommitit i ne otpravlyaet.
--push = commit + push + sverka ls-remote i raw po sha.
Sekretov v kode NET. Uchetka git uzhe v ~/.git-credentials (600), helper store LOKALNO.
"""
import os, sys, time, hashlib, subprocess, urllib.request
HOME = os.path.expanduser("~")
SRC = os.path.join(HOME, "Apps", "Oliver-2", "Margaret-1")
MIR = os.path.join(HOME, "Apps", "M1-upload")
PRE = "Oliver-2/Margaret-1"
DST = os.path.join(MIR, PRE)
URL = "https://github.com/Jack-Smith-123/Andy-1-10.git"
RAW = "https://raw.githubusercontent.com/Jack-Smith-123/Andy-1-10"
ENV = dict(os.environ)
ENV["GIT_TERMINAL_PROMPT"] = "0"
ENV["GIT_ASKPASS"] = ""
ENV["LC_ALL"] = "C"
PUSH = "--push" in sys.argv
MSG = ""
for i, a in enumerate(sys.argv):
    if a == "-m" and i + 1 < len(sys.argv):
        MSG = sys.argv[i + 1]
def g(*a):
    r = subprocess.run(["git"] + list(a), cwd=MIR, capture_output=True, text=True, env=ENV)
    return r.returncode, r.stdout, r.stderr
def G(*a):
    rc, o, e = g(*a)
    if rc != 0:
        print("GIT FAIL:", " ".join(a))
        print((o + e)[-1500:])
        sys.exit(1)
    return o
def blob(path):
    f = open(path, "rb")
    b = f.read()
    f.close()
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest(), len(b)
assert os.path.isdir(os.path.join(MIR, ".git")), "net zerkala ~/Apps/M1-upload"
assert os.path.isdir(SRC), "net lokalnoj Margaret-1"
assert G("config", "--get", "remote.origin.url").strip() == URL, "remote URL ne chistyj HTTPS - STOP"
print("REMOTE_OK chistyj HTTPS, tokena v URL net")
assert PRE in G("sparse-checkout", "list").split(), "sparse ne soderzhit svoju zonu"
print("SPARSE_OK", PRE)
G("config", "--local", "credential.helper", "store")
rc, o, e = g("config", "--get", "user.email")
if rc != 0:
    G("config", "--local", "user.name", "Jack-Smith-123")
    G("config", "--local", "user.email", "smith1100@inbox.ru")
print("IDENT", G("config", "--get", "user.name").strip())
EXC = ["--exclude=venv/", "--exclude=__pycache__/", "--exclude=*.pyc",
       "--exclude=*.bak", "--exclude=*.bak.*", "--exclude=*.bak-*",
       "--include=/logs/", "--include=/logs/frame_cand.json", "--exclude=/logs/*",
       "--exclude=*.tgz"]
def sync():
    G("fetch", "origin", "main")
    G("reset", "--hard", "origin/main")
    G("clean", "-fdx", "--", PRE)
    r = subprocess.run(["rsync", "-a", "--omit-dir-times"] + EXC + [SRC + "/", DST + "/"], capture_output=True, text=True)
    if r.returncode != 0:
        print("RSYNC FAIL", r.stderr[-800:])
        sys.exit(1)
    G("add", "--", PRE)
    lines = [l for l in G("diff", "--cached", "--name-status").splitlines() if l.strip()]
    alien = [l for l in lines if not l.split("\t")[-1].startswith(PRE + "/")]
    dels = [l for l in lines if l.split("\t")[0].startswith("D")]
    if alien:
        print("STOP chuzhie puti v indekse:", alien[:10])
        sys.exit(1)
    if dels:
        print("STOP udalenija v indekse:", dels[:10])
        sys.exit(1)
    print("GUARD_OK chuzhih putej 0, udalenij 0")
    idx = {}
    for l in G("ls-files", "-s", "--", PRE).splitlines():
        meta, path = l.split("\t", 1)
        idx[path] = meta.split()[1]
    bad = []
    total = 0
    for l in lines:
        stt, path = l.split("\t", 1)
        loc = os.path.join(SRC, path[len(PRE) + 1:])
        if not os.path.isfile(loc):
            bad.append((path, "net lokalnogo fajla"))
            continue
        h, n = blob(loc)
        total += n
        if h != idx.get(path):
            bad.append((path, "bajty raznye"))
    if bad:
        print("STOP nesovpadenie bajtov lokal/index:", bad[:10])
        sys.exit(1)
    print("BYTES_OK %d fajlov pobajtovo == lokalnym, %.1f KB" % (len(lines), total / 1024.0))
    return lines
lines = sync()
na = sum(1 for l in lines if l.startswith("A"))
nm = sum(1 for l in lines if l.startswith("M"))
print("IZMENENIJ %d (novyh %d, izmenenyh %d)" % (len(lines), na, nm))
for l in lines:
    stt, path = l.split("\t", 1)
    rel = path[len(PRE) + 1:]
    print("  %s %-46s %8d B" % (stt, rel, os.path.getsize(os.path.join(SRC, rel))))
if not lines:
    print("NET IZMENENIJ: repo uzhe sootvetstvuet lokalke")
    print("=== GITPUSH_PREVIEW_DONE ===")
    sys.exit(0)
if not PUSH:
    print("PREVIEW: nichego ne zakommicheno i ne otpravleno. Otpravka: --push")
    print("=== GITPUSH_PREVIEW_DONE ===")
    sys.exit(0)
if not MSG:
    MSG = "[M1] Margaret-1 sync %s" % time.strftime("%Y-%m-%d %H:%M")
ok = False
for att in range(1, 4):
    if att > 1:
        if not sync():
            print("posle povtora izmenenij net")
            break
    G("commit", "-m", MSG)
    rc, o, e = g("push", "origin", "HEAD:main")
    if rc == 0:
        ok = True
        break
    print("push otvergnut, popytka %d/3:" % att)
    print((o + e)[-600:])
if not ok:
    print("PUSH_NE_UDALSYA: golova repo nami ne tronuta, lokalka cela")
    sys.exit(1)
head = G("rev-parse", "HEAD").strip()
print("COMMIT", head)
r = subprocess.run(["git", "ls-remote", URL, "refs/heads/main"], capture_output=True, text=True, env=ENV)
rem = r.stdout.split()[0] if r.stdout.strip() else "?"
print("LS_REMOTE", rem, "MATCH" if rem == head else "RAZNYJ")
assert rem == head, "golova repo != nash kommit"
for rel in ["config.json", "zone.json", "margaret/nav.py", "margaret/zone.py"]:
    loc = os.path.join(SRC, rel)
    if not os.path.isfile(loc):
        continue
    lh, ln = blob(loc)
    for att in range(3):
        try:
            data = urllib.request.urlopen("%s/%s/%s/%s" % (RAW, head, PRE, rel), timeout=30).read()
            rh = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
            print("RAW %-18s %s %d B" % (rel, "OK" if rh == lh else "RAZNYJ", len(data)))
            break
        except Exception as ex:
            print("RAW", rel, "popytka", att + 1, type(ex).__name__, str(ex)[:90])
            time.sleep(2)
print("=== GITPUSH_DONE ===")
