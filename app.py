import json
import os

import requests
from flask import Flask, jsonify, render_template, request

import peluang as pl

from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


@app.route("/")
def index():
    return render_template("index.html", dist=pl.DIST)


@app.post("/api/hitung")
def hitung():
    kode, v, jenis, a, b = pl.validasi(request.get_json(silent=True) or {})
    hasil = pl.langkah(kode, v, jenis, a, b)
    hasil["grafik"] = pl.grafik(kode, v, jenis, a, b)
    return jsonify(hasil)


def tanya_ai(prompt):
    kunci = os.getenv("GEMINI_API_KEY")
    if not kunci:
        raise RuntimeError("GEMINI_API_KEY belum diisi di terminal.")
    pesan = ""
    for model in [MODEL, "gemini-3.5-flash-lite", "gemini-3.6-flash", "gemini-3.1-flash-lite"]:
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key": kunci},
            json={"contents": [{"parts": [{"text": prompt}]}],
                  "generationConfig": {"responseMimeType": "application/json"}},
            timeout=60,
        )
        if r.ok:
            try:
                return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
            except (KeyError, IndexError, ValueError):
                pesan = f"{model}: jawaban tidak terbaca"
                continue
        try:
            detail = r.json()["error"]["message"]
        except (KeyError, ValueError):
            detail = ""
        pesan = f"{model}: {r.status_code} {detail}"
        print(pesan)
    raise RuntimeError("Semua model gagal. " + pesan)


@app.post("/api/ai")
def ai():
    data = request.get_json(silent=True) or {}
    kode, v, jenis, a, b = pl.validasi(data)
    nama, diskrit, _ = pl.DIST[kode]
    hasil = pl.langkah(kode, v, jenis, a, b)
    tema = str(data.get("tema") or "kehidupan mahasiswa informatika")[:100]
    info = {"distribusi": nama, "parameter": v, "jenis": jenis, "a": a, "b": b,
            "peluang": hasil["peluang"], "rata_rata": hasil["mean"], "varians": hasil["var"],
            "simulasi": data.get("simulasi")}
    pilihan = "eq, le, ge, between" if diskrit else "le, ge, between"
    o = tanya_ai(
        "Kamu asisten praktikum statistika. Data berikut sudah benar, jangan hitung ulang:\n"
        f"{json.dumps(info)}\n"
        "Buat rangkuman seluruh hasil (bandingkan teori dan simulasi bila ada) dan satu studi kasus "
        f"bertema '{tema}' dengan distribusi dan parameter yang sama persis (sebut semua parameter). "
        f"Beri 3 pertanyaan, tiap pertanyaan punya jenis ({pilihan}), a, dan b yang cocok dengan kalimatnya. "
        "Pada diskrit, 'lebih dari k' berarti ge k+1. Jangan tulis jawaban. Teks polos tanpa markdown. "
        'Balas JSON: {"rangkuman":"","judul":"","cerita":"","soal":[{"teks":"","jenis":"","a":0,"b":null}]}'
    )
    soal = []
    for s in o.get("soal", []):
        try:  # kunci jawaban dihitung Python, bukan AI
            _, _, j, sa, sb = pl.validasi({"dist": kode, "params": v, **s})
            k = pl.langkah(kode, v, j, sa, sb)
            soal.append({"teks": s["teks"], "langkah": k["langkah"]})
        except (ValueError, KeyError, TypeError):
            continue
    return jsonify(rangkuman=o.get("rangkuman", ""), judul=o.get("judul", ""),
                   cerita=o.get("cerita", ""), soal=soal)


@app.errorhandler(ValueError)
def salah_input(e):
    return jsonify(error=str(e)), 400


@app.errorhandler(RuntimeError)
@app.errorhandler(requests.RequestException)
def gagal_ai(e):
    pesan = str(e) if isinstance(e, RuntimeError) else "Tidak bisa menghubungi AI. Cek internet."
    return jsonify(error=pesan), 502


if __name__ == "__main__":
    app.run(debug=True)
