from collections import Counter
from typing import Any, Dict, Optional

JENIS_ALIAS = {
    "crack": ("crack", "retak"),
    "pothole": ("pothole", "lubang"),
    "surface_erosion": ("erosion", "erosi", "raveling", "ravelling", "kelupas", "aus"),
}
NAMA_JENIS = {
    "crack": "retak",
    "pothole": "lubang",
    "surface_erosion": "pengelupasan/erosi permukaan",
}
BOBOT_LUAS = {"crack": 0.4, "pothole": 1.0, "surface_erosion": 0.25}
TANGGA = {
    "crack": ["crack_sealing", "patching", "overlay", "overlay"],
    "surface_erosion": ["fog_seal", "slurry_seal", "overlay", "overlay"],
    "pothole": ["patching", "patching", "overlay", "rekonstruksi"],
}
INTENSITAS = {
    "crack_sealing": 1,
    "fog_seal": 1,
    "slurry_seal": 2,
    "patching": 3,
    "overlay": 4,
    "rekonstruksi": 5,
}
AMBANG = {
    "tingkat_rendah_maks": 0.10,
    "tingkat_sedang_maks": 0.30,
    "lubang_sedang": 5,
    "lubang_rekonstruksi": 10,
    "luas_lubang_rekonstruksi": 0.15,
    "confidence_svm_min": 60.0,
    "confidence_yolo_min": 0.60,
}
ALIAS_TINGKAT = {
    "rendah": "rendah", "ringan": "rendah", "low": "rendah",
    "sedang": "sedang", "medium": "sedang", "moderate": "sedang",
    "tinggi": "tinggi", "berat": "tinggi", "high": "tinggi", "severe": "tinggi",
}
INDEKS_TINGKAT = {"rendah": 0, "sedang": 1, "tinggi": 2}
TEKS = {
    "crack_sealing": {
        "tindakan": "Penutupan Retak (Crack Sealing)",
        "risiko_tunda": "Air hujan meresap, melemahkan lapis di bawahnya, dan mengubah retak ringan menjadi retak buaya atau lubang.",
    },
    "fog_seal": {
        "tindakan": "Lapis Permukaan Tipis (Fog Seal)",
        "risiko_tunda": "Butiran agregat terus lepas sehingga permukaan makin kasar, berlubang, dan daya cengkeram ban berkurang.",
    },
    "slurry_seal": {
        "tindakan": "Lapis Permukaan Tipis (Slurry Seal)",
        "risiko_tunda": "Pengelupasan meluas dan air masuk ke lapisan bawah, sehingga akhirnya membutuhkan pelapisan ulang.",
    },
    "patching": {
        "tindakan": "Penambalan (Patching)",
        "risiko_tunda": "Kerusakan setempat melebar dan menyatu, sehingga biaya perbaikan naik menjadi pelapisan ulang.",
    },
    "overlay": {
        "tindakan": "Pelapisan Ulang (Overlay)",
        "risiko_tunda": "Air masuk ke lapis fondasi sehingga kerusakan meluas ke struktur dan akhirnya membutuhkan rekonstruksi.",
    },
    "rekonstruksi": {
        "tindakan": "Rekonstruksi Jalan",
        "risiko_tunda": "Jalan dapat tidak layak dilalui, membahayakan pengguna, dan biaya perbaikan terus meningkat.",
    },
}


def normalisasi_tingkat(label: Any) -> Optional[str]:
    return ALIAS_TINGKAT.get(str(label).lower().strip())


def jenis_standar(nama_kelas: Any) -> Optional[str]:
    nama = str(nama_kelas).lower()
    for jenis, kata in JENIS_ALIAS.items():
        if any(k in nama for k in kata):
            return jenis
    return None


def ringkas_jenis(info: Dict[str, Any]):
    n_j, l_j = Counter(), Counter()
    total_objek = max(info.get("total_objek", 0), 1)
    for nama, jml in info.get("jumlah_per_kelas", {}).items():
        j = jenis_standar(nama)
        if j:
            n_j[j] += jml
            l_j[j] += info.get("luas_per_kelas", {}).get(
                nama, info.get("rasio_luas", 0.0) / total_objek * jml
            )
    return n_j, {j: min(v, 1.0) for j, v in l_j.items()}


def hitung_luas_efektif(info: Dict[str, Any]) -> float:
    _, l_j = ringkas_jenis(info)
    return min(sum(BOBOT_LUAS[j] * v for j, v in l_j.items()), 1.0)


def tingkat_dari_deteksi(info: Dict[str, Any]) -> str:
    n_j, _ = ringkas_jenis(info)
    le = hitung_luas_efektif(info)
    if le < AMBANG["tingkat_rendah_maks"]:
        tingkat = "rendah"
    elif le < AMBANG["tingkat_sedang_maks"]:
        tingkat = "sedang"
    else:
        tingkat = "tinggi"

    n_lubang = n_j.get("pothole", 0)
    if n_lubang >= AMBANG["lubang_rekonstruksi"]:
        tingkat = "tinggi"
    elif n_lubang >= AMBANG["lubang_sedang"] and tingkat == "rendah":
        tingkat = "sedang"
    return tingkat


def rekomendasi_penanganan(
    tingkat: str,
    info: Dict[str, Any],
    confidence: float = 100.0,
    jenis_svm: Optional[str] = None,
) -> Dict[str, Any]:
    n = info.get("total_objek", 0)
    if n <= 0:
        return {
            "tindakan": "Pemeliharaan Rutin / Pemantauan Berkala",
            "risiko_jika_ditunda": "Tidak ada risiko kerusakan mendesak; tetap lakukan inspeksi rutin agar kerusakan dini segera terdeteksi.",
            "jenis_dominan": None,
            "luas_efektif_persen": 0.0,
            "perlu_verifikasi_lapangan": False,
            "alasan": ["Tidak terdeteksi titik kerusakan pada permukaan jalan (kondisi jalan normal)."],
        }

    tingkat_norm = normalisasi_tingkat(tingkat) or "sedang"
    n_j, l_j = ringkas_jenis(info)
    jenis_dominan = n_j.most_common(1)[0][0] if n_j else jenis_standar(jenis_svm)
    luas_ef = hitung_luas_efektif(info)

    struktural = (
        tingkat_norm == "tinggi"
        and "pothole" in n_j
        and (
            n_j["pothole"] >= AMBANG["lubang_rekonstruksi"]
            or l_j.get("pothole", 0) >= AMBANG["luas_lubang_rekonstruksi"]
        )
    )
    idx = 3 if struktural else INDEKS_TINGKAT[tingkat_norm]

    kandidat = [
        (
            INTENSITAS[TANGGA[j][idx if j == "pothole" else min(idx, 2)]],
            j == jenis_dominan,
            TANGGA[j][idx if j == "pothole" else min(idx, 2)],
        )
        for j in n_j
    ]
    kunci = max(kandidat)[2] if kandidat else ["crack_sealing", "patching", "overlay"][min(idx, 2)]
    teks = TEKS[kunci]

    if n_j:
        rincian = ", ".join(f"{v} {NAMA_JENIS[j]}" for j, v in n_j.most_common())
        rasio_luas_pct = info.get("rasio_luas", 0.0) * 100
        alasan = [
            f"Terdeteksi {n} titik kerusakan ({rincian}). Luas kotak deteksi {rasio_luas_pct:.1f}% dari foto, "
            f"setara luas efektif {luas_ef * 100:.1f}% setelah dikoreksi bobot jenis kerusakan. "
            f"Tingkat kerusakan dinilai {tingkat_norm.upper()}."
        ]
    else:
        alasan = [f"Terdeteksi {n} titik kerusakan. Tingkat kerusakan dinilai {tingkat_norm.upper()}."]

    if kunci == "rekonstruksi":
        alasan.append("Terdapat banyak lubang dan/atau cakupan lubang yang luas, yang menandakan kemungkinan kegagalan struktur perkerasan.")
    elif kunci == "overlay":
        alasan.append("Kerusakan cukup luas atau berat namun belum ada indikasi kegagalan struktur, sehingga pelapisan ulang masih memadai.")
    elif kunci in ("fog_seal", "slurry_seal"):
        alasan.append("Kerusakan berupa aus/pengelupasan permukaan tanpa tanda kerusakan struktur.")
    elif kunci == "patching":
        alasan.append("Kerusakan masih terlokalisasi sehingga cukup ditangani dengan penambalan setempat.")

    perlu_verifikasi = False
    if confidence < AMBANG["confidence_svm_min"]:
        perlu_verifikasi = True
        alasan.append(f"Keyakinan model klasifikasi rendah ({confidence:.1f}%).")

    return {
        "tindakan": teks["tindakan"],
        "risiko_jika_ditunda": teks["risiko_tunda"],
        "jenis_dominan": jenis_dominan,
        "luas_efektif_persen": round(luas_ef * 100, 1),
        "perlu_verifikasi_lapangan": perlu_verifikasi,
        "alasan": alasan,
    }
