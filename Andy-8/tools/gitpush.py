# LAB-GITPUSH v1 — синхронизация Andy-8 с витриной через зеркало LAB-upload.
import os, sys, time, hashlib, subprocess, urllib.request
HOME = os.path.expanduser("~")
SRC = os.path.join(HOME, "Apps", "Andy-8")
MIR = os.path.join(HOME, "Apps", "LAB-upload")
PRE = "Andy-8"
DST = os.path.join(MIR, PRE)
URL = "https://github.com/Jack-Smith-123/Andy-1-10.git"
RAW = "https://raw.githubusercontent.com/Jack-Smith-123/Andy-1-10"
NAME = "Jack-Smith-123"
MAIL = "smith1100@inbox.ru"
ENV = dict(os.environ)
ENV["GIT_TERMINAL_PROMPT"] = "0"
ENV["LC_ALL"] = "C"
ENV.pop("GIT_ASKPASS", None)
ENV.pop("SSH_ASKPASS", None)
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
    with open(path, "rb") as f:
        b = f.read()
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest(), len(b)

assert os.path.isdir(os.path.join(MIR, ".git")), "нет зеркала LAB-upload"
assert os.path.isdir(SRC), "нет локальной Andy-8"
assert G("config", "--get", "remote.origin.url").strip() == URL
print("REMOTE_OK")
assert PRE in G("sparse-checkout", "list").split()
print("SPARSE_OK", PRE)

G("config", "--local", "credential.helper", "store")
G("config", "--local", "user.name", NAME)
G("config", "--local", "user.email", MAIL)

EXC = ["--exclude=venv/", "--exclude=__pycache__/", "--exclude=*.pyc",
       "--exclude=*.bak*", "--exclude=*.pre_*", "--exclude=*.tgz",
       "--exclude=report/", "--exclude=audio/", "--exclude=data/", "--exclude=shots/", "--exclude=mini/", "--exclude=recycle/", "--exclude=try*/", "--exclude=test1.json", "--exclude=*.broken_paste"]

def sync():
    G("fetch", "origin", "main")
    G("reset", "--hard", "origin/main")
    G("clean", "-fdx", "--", PRE)
    r = subprocess.run(["rsync", "-a", "--omit-dir-times"] + EXC + [SRC + "/", DST + "/"], capture_output=True, text=True)
    if r.returncode != 0:
        print("RSYNC FAIL", r.stderr[-800:]); sys.exit(1)
    G("add", "--", PRE)
    lines = [l for l in G("diff", "--cached", "--name-status").splitlines() if l.strip()]
    alien = [l for l in lines if not l.split("\t")[-1].startswith(PRE + "/")]
    dels = [l for l in lines if l.split("\t")[0].startswith("D")]
    if alien: print("STOP чужие пути:", alien[:10]); sys.exit(1)
    if dels: print("STOP удаления:", dels[:10]); sys.exit(1)
    print("GUARD_OK чужих 0, удалений 0")
    idx = {}
    for l in G("ls-files", "-s", "--", PRE).splitlines():
        meta, path = l.split("\t", 1)
        idx[path] = meta.split()[1]
    bad = []; total = 0
    for l in lines:
        stt, path = l.split("\t", 1)
        loc = os.path.join(SRC, path[len(PRE) + 1:])
        if not os.path.isfile(loc): bad.append((path, "нет файла")); continue
        h, n = blob(loc); total += n
        if h != idx.get(path): bad.append((path, "байты разные"))
    if bad: print("STOP байты:", bad[:10]); sys.exit(1)
    print("BYTES_OK %d файлов, %.1f KB" % (len(lines), total / 1024.0))
    return lines

lines = sync()
na = sum(1 for l in lines if l.startswith("A"))
nm = sum(1 for l in lines if l.startswith("M"))
print("ИЗМЕНЕНИЙ %d (новых %d, измененных %d)" % (len(lines), na, nm))
for l in lines:
    stt, path = l.split("\t", 1)
    rel = path[len(PRE) + 1:]
    print("  %s %-46s %8d B" % (stt, rel, os.path.getsize(os.path.join(SRC, rel))))

if not lines:
    print("НЕТ ИЗМЕНЕНИЙ"); print("=== GITPUSH_PREVIEW_DONE ==="); sys.exit(0)
if not PUSH:
    print("PREVIEW: ничего не отправлено. Для пуша: --push"); print("=== GITPUSH_PREVIEW_DONE ==="); sys.exit(0)

if not MSG: MSG = "[LAB] Andy-8 sync %s" % time.strftime("%Y-%m-%d %H:%M")
ok = False; err = ""
for att in range(1, 4):
    if att > 1:
        if not sync(): break
    G("commit", "-m", MSG)
    rc, o, e = g("push", "origin", "HEAD:main")
    if rc == 0: ok = True; break
    err = o + e; print("push отвергнут %d/3:" % att); print(err[-600:])
if not ok:
    print("PUSH_FAIL"); sys.exit(1)

head = G("rev-parse", "HEAD").strip()
print("COMMIT", head)
G("fetch", "origin", "main")
rem = G("rev-parse", "origin/main").strip()
if g("merge-base", "--is-ancestor", head, "origin/main")[0] != 0:
    print("ANCESTOR_FAIL"); sys.exit(1)
print("ANCESTOR_OK")

bad = 0
for rel in ["tools/roi_editor.py", "tools/roi_shapes.py", "tools/burst.py"]:
    loc = os.path.join(SRC, rel)
    if not os.path.isfile(loc): continue
    lh, ln = blob(loc)
    got = False
    for att in range(3):
        try:
            data = urllib.request.urlopen("%s/%s/%s/%s" % (RAW, head, PRE, rel), timeout=40).read()
            rh = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
            same = (rh == lh)
            print("RAW %-22s %s" % (rel, "OK" if same else "DIFF"))
            if not same: bad += 1
            got = True; break
        except Exception as ex:
            time.sleep(2)
    if not got: bad += 1
if bad: print("RAW_FAIL %d" % bad); sys.exit(1)
print("=== GITPUSH_DONE ===")
