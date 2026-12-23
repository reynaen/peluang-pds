const $ = (id) => document.getElementById(id);
const buat = (tag, teks, kelas) => {
  const e = document.createElement(tag);
  if (teks) e.textContent = teks;
  if (kelas) e.className = kelas;
  return e;
};
const rumus = (el, tex) => katex.render(tex, el, { displayMode: true, throwOnError: false });
let chart, data, input, timer, i = 0, frek = [], kena = 0, total = 0;

function pilihDist() {
  const [, diskrit, params] = DIST[$("dist").value];
  $("params").replaceChildren(...params.map(([key, label, def]) => {
    const div = buat("div"), lab = buat("label", label), inp = buat("input");
    Object.assign(inp, { id: "p-" + key, type: "number", step: "any", value: def });
    lab.htmlFor = inp.id;
    div.append(lab, inp);
    return div;
  }));
  const jenis = { eq: "P(X = a)", le: "P(X ≤ a)", ge: "P(X ≥ a)", between: "P(a ≤ X ≤ b)" };
  if (!diskrit) delete jenis.eq;
  $("jenis").replaceChildren(...Object.entries(jenis).map(([k, t]) => new Option(t, k)));
  const awal = { binomial: [5], hipergeometrik: [4], geometrik: [4], poisson: [6], normal: [85], uniform: [7], gamma: [8], beta: [0.4] };
  $("a").value = awal[$("dist").value][0];
  $("b").value = "";
  $("hasil").hidden = true;
  cekB();
}
const cekB = () => { $("kotak-b").hidden = $("jenis").value !== "between"; };

function bacaForm() {
  const kode = $("dist").value;
  const params = Object.fromEntries(DIST[kode][2].map(([k]) => [k, $("p-" + k).value]));
  return { dist: kode, params, jenis: $("jenis").value, a: $("a").value, b: $("b").value };
}

async function kirim(url, isi) {
  const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(isi) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error || "Server error. Lihat terminal.");
  return j;
}

function daftarLangkah(wadah, langkah) {
  wadah.replaceChildren(...langkah.map(([judul, tex]) => {
    const li = buat("li"), m = buat("div", "", "math");
    li.append(buat("strong", judul), m);
    rumus(m, tex);
    return li;
  }));
}

function reset() {
  clearInterval(timer);
  timer = null; i = 0; kena = 0; total = 0;
  frek = data.grafik.teori.map(() => 0);
  $("jalan").textContent = "Jalankan simulasi";
  $("stat").textContent = "Simulasi belum dijalankan (5.000 sampel).";
}

$("form").onsubmit = async (e) => {
  e.preventDefault();
  $("pesan").textContent = "";
  const isi = bacaForm();
  try {
    data = await kirim("/api/hitung", isi);
  } catch (err) {
    $("pesan").textContent = err.message;
    return;
  }
  input = isi;
  $("hasil").hidden = false;
  $("jawab").textContent = "Peluang = " + +data.peluang.toFixed(6);
  rumus($("rumus"), data.rumus);
  daftarLangkah($("langkah"), data.langkah);
  $("ai").replaceChildren();
  reset();
  $("tombol-ai").click();
  const g = data.grafik;
  if (chart) chart.destroy();
  chart = new Chart($("grafik"), {
    data: {
      labels: g.label,
      datasets: [
        { type: "line", label: "Teori", data: g.teori, borderColor: "#a61e4d", backgroundColor: "#a61e4d", pointRadius: 2, tension: 0.2 },
        { type: "bar", label: "Simulasi", data: frek.map(() => null), backgroundColor: "#f06595", grouped: false, barPercentage: 0.5 },
        { type: "bar", label: "Daerah dicari", data: g.teori.map((y, k) => (g.pilih[k] ? y : null)), backgroundColor: "#ffd6e7", grouped: false },
      ],
    },
    options: { maintainAspectRatio: false, animation: false, scales: { y: { beginAtZero: true, title: { display: true, text: "Peluang" } } } },
  });
};

$("jalan").onclick = () => {
  if (timer) { clearInterval(timer); timer = null; $("jalan").textContent = "Lanjutkan"; return; }
  if (i >= data.grafik.bin.length) reset();
  $("jalan").textContent = "Jeda";
  timer = setInterval(() => {
    const g = data.grafik;
    for (let n = 0; n < 25 && i < g.bin.length; n++, i++) {
      if (g.bin[i] >= 0) frek[g.bin[i]]++;
      kena += g.kena[i];
      total += g.nilai[i];
    }
    chart.data.datasets[1].data = frek.map((f) => f / i);
    chart.update();
    $("stat").textContent = `Sampel: ${i} | Peluang simulasi: ${(kena / i).toFixed(4)} (teori ${data.peluang.toFixed(4)}) | Rata-rata: ${(total / i).toFixed(4)} (teori ${data.mean.toFixed(4)})`;
    if (i >= g.bin.length) { clearInterval(timer); timer = null; $("jalan").textContent = "Ulangi simulasi"; }
  }, 50);
};

$("tombol-ai").onclick = async () => {
  const tombol = $("tombol-ai"), wadah = $("ai"), asal = data;
  tombol.disabled = true;
  wadah.replaceChildren(buat("p", "AI sedang menyusun..."));
  try {
    const simulasi = i ? { sampel: i, peluang: kena / i, rata_rata: total / i } : null;
    const o = await kirim("/api/ai", { ...input, tema: $("tema").value, simulasi });
    if (asal !== data) return;
    wadah.replaceChildren(buat("h3", "Rangkuman"), buat("p", o.rangkuman, "teks"), buat("h3", o.judul), buat("p", o.cerita, "teks"));
    o.soal.forEach((s, n) => {
      const det = buat("details"), ol = buat("ol");
      det.append(buat("summary", "Lihat kunci jawaban"), ol);
      wadah.append(buat("p", `${n + 1}. ${s.teks}`), det);
      daftarLangkah(ol, s.langkah);
    });
  } catch (err) {
    wadah.replaceChildren(buat("p", err.message));
  } finally {
    tombol.disabled = false;
  }
};

$("dist").onchange = pilihDist;
$("jenis").onchange = cekB;
pilihDist();
