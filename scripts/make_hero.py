#!/usr/bin/env python3
"""Build the home page's elastic network from a C-alpha trace (run once; needs numpy).

    python scripts/make_hero.py site/data/kras-4obe-ca.txt site/assets/enm.json

- Gaussian network model (Kirchhoff matrix, 7.3 A cutoff): residue mobility, the
  diagonal of the pseudo-inverse, which predicts the shape of crystallographic B-factors.
  The page colors residues by it, rigid to mobile.
- Anisotropic network model (Hessian, 15 A cutoff): the lowest normal modes, which the
  page plays back as the network's slow collective motion.
- Contacts within 7.5 A are drawn as springs; consecutive residues as the backbone.
Coordinates are centered and rotated onto their principal axes, so the long axis lies
across the screen and the third axis gives depth.
"""
import json, sys
import numpy as np

GNM_CUTOFF, ANM_CUTOFF, DRAW_CUTOFF, N_MODES = 7.3, 15.0, 7.5, 4


def main(src, dst):
    rows = [l.split() for l in open(src) if l.strip() and not l.startswith("#")]
    X = np.array([[float(v) for v in r[1:4]] for r in rows])
    n = len(X)
    X = X - X.mean(axis=0)
    _, _, axes = np.linalg.svd(X, full_matrices=False)
    X = X @ axes.T  # principal axes: x widest, z depth
    D = np.linalg.norm(X[:, None] - X[None], axis=2)

    # GNM mobility
    K = -(D < GNM_CUTOFF).astype(float)
    np.fill_diagonal(K, 0)
    np.fill_diagonal(K, -K.sum(axis=1))
    w, v = np.linalg.eigh(K)
    keep = w > 1e-8
    msf = (v[:, keep] ** 2 / w[keep]).sum(axis=1)
    mobility = (msf - msf.min()) / (msf.max() - msf.min())

    # ANM modes
    H = np.zeros((3 * n, 3 * n))
    for i in range(n):
        for j in range(i + 1, n):
            if D[i, j] < ANM_CUTOFF:
                r = (X[j] - X[i])[:, None]
                block = -(r @ r.T) / D[i, j] ** 2
                H[3*i:3*i+3, 3*j:3*j+3] = block
                H[3*j:3*j+3, 3*i:3*i+3] = block
                H[3*i:3*i+3, 3*i:3*i+3] -= block
                H[3*j:3*j+3, 3*j:3*j+3] -= block
    lam, vec = np.linalg.eigh(H)
    lam, vec = lam[6:6 + N_MODES], vec[:, 6:6 + N_MODES]  # skip rigid-body modes
    freq = np.sqrt(lam / lam[0])

    contacts = [[i, j] for i in range(n) for j in range(i + 2, n) if D[i, j] < DRAW_CUTOFF]
    out = {
        "source": "KRAS, PDB 4OBE chain A, C-alpha atoms",
        "n": n,
        "pos": np.round(X, 2).tolist(),
        "mobility": np.round(mobility, 3).tolist(),
        "contacts": contacts,
        "modes": [{"freq": round(float(f), 3), "vec": np.round(vec[:, k].reshape(n, 3), 4).tolist()}
                  for k, f in enumerate(freq)],
    }
    json.dump(out, open(dst, "w"), separators=(",", ":"))
    print(f"{n} residues, {len(contacts)} springs drawn, modes at relative frequencies {np.round(freq, 2).tolist()}; "
          f"most mobile residues: {(np.argsort(-mobility)[:8] + 1).tolist()}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
