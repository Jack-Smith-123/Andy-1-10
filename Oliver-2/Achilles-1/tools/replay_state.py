"""MARS-REPLAY v1 — регрессионный гейт по именам: кадр -> состояние, сверка с ожиданием."""
import json
import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from achilles.state import read_state

MARS_REPLAY_V1 = "MARS-REPLAY v1"


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(root, "logs", "regress_mars_state.txt")
    rois = json.load(open(os.path.join(root, "data", "rois_mars.json"), encoding="utf-8"))["rois"]
    bad = 0
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        name, expected_s = line.split(" ", 1)
        expected = json.loads(expected_s)
        im = np.array(Image.open(os.path.join(root, name)).convert("RGB"))
        got = read_state(im, rois)
        if got == expected:
            print("ok " + name)
        else:
            bad += 1
            print("FAIL " + name)
            print("  expected: " + json.dumps(expected, ensure_ascii=False, sort_keys=True))
            print("  got:      " + json.dumps(got, ensure_ascii=False, sort_keys=True))
    if bad:
        print("REPLAY FAILED: %d" % bad)
        sys.exit(1)
    print("REPLAY OK")


if __name__ == "__main__":
    main()
