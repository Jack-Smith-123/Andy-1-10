# MARGARET-GITPUSH v2
"""Obnovlenie TOLKO zony Margaret-1 v repo Andy-1-10 cherez zerkalo ~/Apps/M1-upload.
PREVIEW po umolchaniyu: fetch+rsync+strazhi, NICHEGO ne kommitit i ne otpravlyaet.
--push = commit + push + sverka: nash kommit = PREDOK golovy (ne ravenstvo) + raw po sha.
v2: lichnost VSEGDA pod konvenciyu repo (lokalno); sverka predkom; raw = GEJT, ne diagnostika.
Sekretov v kode NET. Uchetka git v ~/.git-credentials (600), helper store LOKALNO v zerkale.
"""
import os, sys, time, hashlib, subprocess, urllib.request
HOME = os.path.expanduser("~")
SRC = os.path.join(HOME, "Apps", "Oliver-2", "Margaret-1")
MIR = os.path.join(HOME, "Apps", "M1-upload")
PRE = "Oliver-2/Margaret-1"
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
rc1, o1, e1 = g("config", "--get", "user.name")
rc2, o2, e2 = g("config", "--get", "user.email")
print("IDENT bylo:", (o1.strip() or "(net)") + " <" + (o2.strip() or "(net)") + ">")
G("config", "--local", "user.name", NAME)
G("config", "--local", "user.email", MAIL)
now = G("config", "--local", "--get", "user.name").strip() + " <" + G("config", "--local", "--get", "user.email").strip() + ">"
print("IDENT stalo:", now)
assert now == NAME + " <" + MAIL + ">", "lichnost ne vystavlena"
print("AVTOR V REPO:", G("log", "-1", "--format=%an <%ae>", "origin/main").strip())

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
err = ""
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
    err = o + e
    print("push otvergnut, popytka %d/3:" % att)
    print(err[-600:])

if not ok:
    if ("403" in err) or ("401" in err) or ("Authentication" in err) or ("could not read" in err):
        print("POHOZHE NA TOKEN: istyok ili net prava zapisi. Vvod skrytyj, v terminale, ne v chat.")
    print("PUSH_NE_UDALSYA: golova repo nami ne tronuta, lokalka cela")
    sys.exit(1)

head = G("rev-parse", "HEAD").strip()
print("COMMIT", head)
print("AVTOR KOMMITA:", G("log", "-1", "--format=%an <%ae>", head).strip())

G("fetch", "origin", "main")
rem = G("rev-parse", "origin/main").strip()
print("REMOTE main", rem)

if g("merge-base", "--is-ancestor", head, "origin/main")[0] != 0:
    print("GITPUSH_FAIL: nash kommit NE v istorii golovy repo")
    sys.exit(1)
print("ANCESTOR_OK", "golova == nash kommit" if rem == head else "golova ushla vperyod (drugoj chat) - eto normalno")

bad = 0
for rel in ["config.json", "zone.json", "margaret/nav.py", "margaret/zone.py", "tools/gitpush.py"]:
    loc = os.path.join(SRC, rel)
    if not os.path.isfile(loc):
        continue
    lh, ln = blob(loc)
    got = False
    for att in range(3):
        try:
            data = urllib.request.urlopen("%s/%s/%s/%s" % (RAW, head, PRE, rel), timeout=40).read()
            rh = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
            same = (rh == lh)
            print("RAW %-22s %s %d B" % (rel, "OK" if same else "RAZNYJ", len(data)))
            if not same:
                bad += 1
            got = True
            break
        except Exception as ex:
            print("RAW", rel, "popytka", att + 1, type(ex).__name__, str(ex)[:90])
            time.sleep(2)
    if not got:
        bad += 1

if bad:
    print("GITPUSH_FAIL: sverka raw ne podtverzhdena, problem %d" % bad)
    sys.exit(1)

print("=== GITPUSH_DONE ===")
