"""Semua hitungan distribusi (pakai scipy)."""
import math
import numpy as np
from scipy import stats

# kode: (nama, diskrit?, [(key, label, default)])
DIST = {
    "binomial": ("Binomial", True, [("n", "n (jumlah percobaan)", 10), ("p", "p (peluang sukses)", 0.5)]),
    "hipergeometrik": ("Hipergeometrik", True, [("N", "N (ukuran populasi)", 50), ("K", "K (sukses di populasi)", 20), ("n", "n (ukuran sampel)", 10)]),
    "geometrik": ("Geometrik", True, [("p", "p (peluang sukses)", 0.25)]),
    "poisson": ("Poisson", True, [("lam", "λ (rata-rata kejadian)", 4)]),
    "normal": ("Normal", False, [("mu", "μ (rata-rata)", 70), ("sigma", "σ (simpangan baku)", 10)]),
    "uniform": ("Uniform", False, [("c", "c (batas bawah)", 0), ("d", "d (batas atas)", 10)]),
    "gamma": ("Gamma", False, [("alpha", "α (bentuk)", 3), ("beta", "β (skala)", 2)]),
    "beta": ("Beta", False, [("alpha", "α", 2), ("beta", "β", 5)]),
}

RUMUS = {
    "binomial": r"P(X=k)=\binom{n}{k}p^k(1-p)^{n-k}",
    "hipergeometrik": r"P(X=k)=\frac{\binom{K}{k}\binom{N-K}{n-k}}{\binom{N}{n}}",
    "geometrik": r"P(X=k)=(1-p)^{k-1}p",
    "poisson": r"P(X=k)=\frac{e^{-\lambda}\lambda^k}{k!}",
    "normal": r"f(x)=\frac{1}{\sigma\sqrt{2\pi}}e^{-\frac{(x-\mu)^2}{2\sigma^2}},\quad Z=\frac{x-\mu}{\sigma}",
    "uniform": r"f(x)=\frac{1}{d-c},\quad F(x)=\frac{x-c}{d-c}",
    "gamma": r"f(x)=\frac{x^{\alpha-1}e^{-x/\beta}}{\beta^\alpha\Gamma(\alpha)},\quad x>0",
    "beta": r"f(x)=\frac{\Gamma(\alpha+\beta)}{\Gamma(\alpha)\Gamma(\beta)}x^{\alpha-1}(1-x)^{\beta-1}",
}


def angka(v):
    return f"{v:.6g}"


def validasi(data):
    kode = data.get("dist")
    if kode not in DIST:
        raise ValueError("Distribusi tidak dikenal.")
    _, diskrit, params = DIST[kode]
    v = {}
    for key, label, _d in params:
        try:
            x = float(data["params"][key])
        except (KeyError, TypeError, ValueError):
            raise ValueError(f"Isi {label} dengan angka.")
        if not math.isfinite(x) or abs(x) > 100000:
            raise ValueError(f"{label} di luar batas.")
        v[key] = int(x) if x.is_integer() else x

    def syarat(ok, pesan):
        if not ok:
            raise ValueError(pesan)

    if kode == "binomial":
        syarat(isinstance(v["n"], int) and 1 <= v["n"] <= 1000, "n harus bulat, 1 sampai 1000.")
        syarat(0 <= v["p"] <= 1, "p harus antara 0 dan 1.")
    elif kode == "hipergeometrik":
        syarat(all(isinstance(x, int) for x in v.values()), "N, K, n harus bilangan bulat.")
        syarat(0 <= v["K"] <= v["N"] and 1 <= v["n"] <= min(v["N"], 1000), "Syarat: 0 ≤ K ≤ N dan 1 ≤ n ≤ N (n maks 1000).")
    elif kode == "geometrik":
        syarat(0.001 <= v["p"] <= 1, "p harus antara 0,001 dan 1.")
    elif kode == "poisson":
        syarat(0 < v["lam"] <= 500, "λ harus lebih dari 0, maks 500.")
    elif kode == "normal":
        syarat(v["sigma"] > 0, "σ harus lebih dari 0.")
    elif kode == "uniform":
        syarat(v["d"] > v["c"], "d harus lebih besar dari c.")
    else:
        syarat(0 < v["alpha"] <= 500 and 0 < v["beta"] <= 500, "α dan β harus lebih dari 0, maks 500.")

    jenis = data.get("jenis")
    boleh = ["eq", "le", "ge", "between"] if diskrit else ["le", "ge", "between"]
    syarat(jenis in boleh, "Jenis peluang tidak cocok.")
    try:
        a = float(data.get("a"))
        b = float(data.get("b")) if jenis == "between" else None
    except (TypeError, ValueError):
        raise ValueError("Isi nilai a (dan b) dengan angka.")
    syarat(math.isfinite(a) and (b is None or (math.isfinite(b) and b >= a)), "b tidak boleh lebih kecil dari a.")
    a = int(a) if a.is_integer() else a
    if b is not None and b.is_integer():
        b = int(b)
    return kode, v, jenis, a, b


def objek(kode, v):
    if kode == "binomial":
        return stats.binom(v["n"], v["p"])
    if kode == "hipergeometrik":
        return stats.hypergeom(v["N"], v["K"], v["n"])
    if kode == "geometrik":
        return stats.geom(v["p"])
    if kode == "poisson":
        return stats.poisson(v["lam"])
    if kode == "normal":
        return stats.norm(v["mu"], v["sigma"])
    if kode == "uniform":
        return stats.uniform(v["c"], v["d"] - v["c"])
    if kode == "gamma":
        return stats.gamma(v["alpha"], scale=v["beta"])
    return stats.beta(v["alpha"], v["beta"])


def rentang(diskrit, jenis, a, b):
    lo = -math.inf if jenis == "le" else a
    hi = math.inf if jenis == "ge" else (b if jenis == "between" else a)
    if diskrit:
        if jenis == "eq" and a != int(a):
            return 1, 0
        lo = lo if lo == -math.inf else math.ceil(lo)
        hi = hi if hi == math.inf else math.floor(hi)
    return lo, hi


def peluang(X, diskrit, lo, hi):
    if lo > hi:
        return 0.0
    if diskrit:
        kiri = 0.0 if lo == -math.inf else X.cdf(lo - 1)
    else:
        kiri = 0.0 if lo == -math.inf else X.cdf(lo)
    if hi == math.inf:
        return float(1 - kiri) if lo == -math.inf else float(X.sf(lo - 1 if diskrit else lo))
    return float(max(0.0, X.cdf(hi) - kiri))


def teks_cari(jenis, a, b):
    return {"eq": f"P(X={a})", "le": rf"P(X\le {a})", "ge": rf"P(X\ge {a})",
            "between": rf"P({a}\le X\le {b})"}[jenis]


def suku(kode, v, k, X):
    q = angka(1 - v.get("p", 0))
    isi = {
        "binomial": lambda: rf"\binom{{{v['n']}}}{{{k}}}({v['p']})^{{{k}}}({q})^{{{v['n']-k}}}",
        "hipergeometrik": lambda: rf"\frac{{\binom{{{v['K']}}}{{{k}}}\binom{{{v['N']-v['K']}}}{{{v['n']-k}}}}}{{\binom{{{v['N']}}}{{{v['n']}}}}}",
        "geometrik": lambda: rf"({q})^{{{k-1}}}({v['p']})",
        "poisson": lambda: rf"\frac{{e^{{-{v['lam']}}}({v['lam']})^{{{k}}}}}{{{k}!}}",
    }[kode]()
    return rf"P(X={k})={isi}={angka(X.pmf(k))}"


def langkah(kode, v, jenis, a, b):
    diskrit = DIST[kode][1]
    X = objek(kode, v)
    lo, hi = rentang(diskrit, jenis, a, b)
    p = peluang(X, diskrit, lo, hi)
    Q = teks_cari(jenis, a, b)
    simbol = {"lam": r"\lambda", "mu": r"\mu", "sigma": r"\sigma", "alpha": r"\alpha", "beta": r"\beta"}
    diketahui = r",\; ".join(f"{simbol.get(k, k)}={x}" for k, x in v.items())
    L = [["Diketahui dan ditanya", rf"{diketahui},\quad \text{{dicari }}{Q}"], ["Rumus", RUMUS[kode]]]

    if diskrit:
        dasar, atas = (int(x) if math.isfinite(x) else x for x in X.support())
        s, e = int(max(lo, dasar)) if math.isfinite(lo) else dasar, min(hi, atas)
        if s > e:
            L.append(["Periksa rentang", rf"\text{{Tidak ada nilai X yang memenuhi, }}{Q}=0"])
        else:
            komplemen = e == math.inf
            if komplemen:
                s, e = dasar, s - 1
            e = int(e)
            if komplemen:
                L.append(["Pakai komplemen", f"{Q}=1" if e < s else rf"{Q}=1-\sum_{{k={s}}}^{{{e}}}P(X=k)"])
            elif e > s:
                L.append(["Uraikan", rf"{Q}=\sum_{{k={s}}}^{{{e}}}P(X=k)"])
            daftar = list(range(s, e + 1))
            if len(daftar) > 8:
                daftar = daftar[:6] + daftar[-2:]
            for k in daftar:
                L.append([f"Suku k = {k}", suku(kode, v, k, X)])
            if e - s + 1 > 8:
                L.append(["Suku lainnya", rf"\text{{k dari {s} sampai {e} dihitung dengan cara yang sama}}"])
    else:
        L.append(["Nyatakan dengan F(x)", {"le": f"{Q}=F({a})", "ge": f"{Q}=1-F({a})", "between": f"{Q}=F({b})-F({a})"}[jenis]])
        for t in ([a, b] if jenis == "between" else [a]):
            F = angka(X.cdf(t))
            if kode == "normal":
                z = angka((t - v["mu"]) / v["sigma"])
                isi = rf"z=\frac{{{t}-{v['mu']}}}{{{v['sigma']}}}={z},\quad F({t})=\Phi({z})={F}"
            elif kode == "uniform" and v["c"] <= t <= v["d"]:
                isi = rf"F({t})=\frac{{{t}-({v['c']})}}{{{v['d']}-({v['c']})}}={F}"
            elif kode == "uniform":
                isi = rf"F({t})={F}\quad\text{{(di luar selang)}}"
            else:
                isi = rf"F({t})=\int_{{0}}^{{{t}}}f(x)\,dx={F}\quad\text{{(numerik)}}"
            L.append([f"Hitung F({t})", isi])

    mean, var = float(X.mean()), float(X.var())
    L.append(["Rata-rata dan varians", rf"\mu={angka(mean)},\;\sigma^2={angka(var)},\;\sigma={angka(math.sqrt(var))}"])
    L.append(["Kesimpulan", rf"{Q}={angka(p)}\;({p*100:.2f}\%)"])
    return {"peluang": p, "rumus": RUMUS[kode], "langkah": L, "mean": mean, "var": var}


def grafik(kode, v, jenis, a, b, n_sim=5000):
    diskrit = DIST[kode][1]
    X = objek(kode, v)
    lo, hi = rentang(diskrit, jenis, a, b)
    sampel = X.rvs(size=n_sim, random_state=np.random.default_rng())
    if diskrit:
        kiri, kanan = int(X.ppf(0.0005)), int(X.ppf(0.9995))
        kiri = max(kiri, int(X.support()[0]))
        w = max(1, math.ceil((kanan - kiri + 1) / 50))
        nbin = math.ceil((kanan - kiri + 1) / w)
        tepi = [kiri + i * w for i in range(nbin + 1)]
        label = [str(t) if w == 1 else f"{t}-{t+w-1}" for t in tepi[:-1]]
        teori = [float(X.cdf(t + w - 1) - X.cdf(t - 1)) for t in tepi[:-1]]
        pilih = [any(lo <= k <= hi for k in range(t, t + w)) for t in tepi[:-1]]
        idx = np.floor((sampel - kiri) / w).astype(int)
    else:
        if kode == "uniform":
            kiri, kanan = v["c"], v["d"]
        elif kode == "beta":
            kiri, kanan = 0, 1
        else:
            kiri, kanan = float(X.ppf(0.0005)), float(X.ppf(0.9995))
        nbin = 40
        tepi = np.linspace(kiri, kanan, nbin + 1)
        w = (kanan - kiri) / nbin
        label = [f"{(tepi[i]+tepi[i+1])/2:.3g}" for i in range(nbin)]
        teori = [float(X.cdf(tepi[i + 1]) - X.cdf(tepi[i])) for i in range(nbin)]
        pilih = [bool(lo <= (tepi[i] + tepi[i + 1]) / 2 <= hi) for i in range(nbin)]
        idx = np.floor((sampel - kiri) / w).astype(int)
    idx = np.where((idx >= 0) & (idx < nbin), idx, -1)
    kena = (sampel >= lo) & (sampel <= hi)
    return {"label": label, "teori": teori, "pilih": pilih,
            "bin": idx.astype(int).tolist(), "kena": kena.astype(int).tolist(),
            "nilai": [round(float(x), 5) for x in sampel]}
