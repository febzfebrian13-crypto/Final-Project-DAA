"""Penjadwalan shift jaga dengan graph coloring (data SIMULASI).
Simpul = posisi jaga, sisi = tidak boleh orang yang sama, warna = orang.
Versi: satu orang boleh maksimal MAKS_SHIFT_HARI shift per hari.
"""
import time
from itertools import combinations

HARI = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
SHIFT = ["Pagi", "Siang", "Malam"]
ORANG = ["Naznin", "Fawwaz", "Febrian", "James", "Martin", "Louis", "Carmen", "Stella", "Ana"]                # calon petugas
MAKS_SHIFT_HARI = 2                                          # batas shift per orang per hari
LIBUR = {"Naznin": {"Sel"}, "Fawwaz": {"Sen"}, "Febrian": {"Rab", "Kam"},
         "James": {"Jum"}, "Martin": {"Min"}, "Louis": {"Sel"}, "Carmen": {"Rab"}, "Stella": {"Jum"}, "Ana": {"Min"}}  # hari berhalangan


def butuh(hari):
    """Jumlah petugas per shift; akhir pekan lebih banyak."""
    return 3 if hari in ("Sab", "Min") else 2


def buat_graf():
    simpul = [(h, s, i) for h in range(7) for s in range(3)
              for i in range(butuh(HARI[h]))]
    graf = {v: set() for v in simpul}
    for u, v in combinations(simpul, 2):        # u selalu lebih awal dari v
        sehari = u[0] == v[0] and u[1] == v[1]      # shift yang sama tidak boleh orang sama
        malam_lalu_pagi = v[0] == u[0] + 1 and u[1] == 2 and v[1] == 0
        if sehari or malam_lalu_pagi:
            graf[u].add(v)
            graf[v].add(u)
    return graf


def shift_hari_ini(o, hari, jadwal):
    """Jumlah shift yang sudah dipegang orang o pada hari tsb."""
    return sum(1 for n, x in jadwal.items() if x == o and n[0] == hari)


def kandidat(v, graf, jadwal, orang):
    """Orang yang boleh mengisi posisi v."""
    terpakai = {jadwal[n] for n in graf[v] if n in jadwal}
    return [o for o in orang
            if o not in terpakai and HARI[v[0]] not in LIBUR.get(o, ())
            and shift_hari_ini(o, v[0], jadwal) < MAKS_SHIFT_HARI]


def pilih_orang(boleh, jadwal):
    """Utamakan yang sudah bertugas (hemat orang), lalu yang bebannya paling sedikit."""
    beban = {o: 0 for o in boleh}
    for o in jadwal.values():
        if o in beban:
            beban[o] += 1
    return sorted(boleh, key=lambda o: (beban[o] == 0, beban[o], o))


def kunci_dsatur(v, graf, jadwal, orang):
    # pilihan paling sedikit dulu (DSATUR yang memperhitungkan hari libur),
    # seri: derajat terbesar
    return (len(kandidat(v, graf, jadwal, orang)), -len(graf[v]), v)


def welch_powell(graf):
    jadwal = {}
    for v in sorted(graf, key=lambda v: (-len(graf[v]), v)):
        boleh = kandidat(v, graf, jadwal, ORANG)
        if not boleh:
            return None
        jadwal[v] = pilih_orang(boleh, jadwal)[0]
    return jadwal


def dsatur(graf):
    jadwal = {}
    while len(jadwal) < len(graf):
        v = min((x for x in graf if x not in jadwal),
                key=lambda x: kunci_dsatur(x, graf, jadwal, ORANG))
        boleh = kandidat(v, graf, jadwal, ORANG)
        if not boleh:
            return None
        jadwal[v] = pilih_orang(boleh, jadwal)[0]
    return jadwal


def backtracking(graf, batas_detik=30):
    """Coba k = 1, 2, ... orang. Solusi pertama = jumlah orang minimum."""
    mulai = time.perf_counter()

    def isi(jadwal, orang):
        if time.perf_counter() - mulai > batas_detik:
            raise TimeoutError
        if len(jadwal) == len(graf):
            return jadwal
        v = min((x for x in graf if x not in jadwal),
                key=lambda x: kunci_dsatur(x, graf, jadwal, orang))
        for o in pilih_orang(kandidat(v, graf, jadwal, orang), jadwal):
            jadwal[v] = o
            if isi(jadwal, orang):
                return jadwal
            del jadwal[v]
        return None

    # batas bawah: semua posisi dalam satu hari harus orang berbeda
    bawah = max(max(butuh(h), -(-3 * butuh(h) // MAKS_SHIFT_HARI)) for h in HARI)
    for k in range(bawah, len(ORANG) + 1):
        for tim in combinations(ORANG, k):
            # lewati tim yang jumlah orang tersedianya kurang pada suatu hari
            if any(MAKS_SHIFT_HARI * sum(d not in LIBUR.get(o, ()) for o in tim) < 3 * butuh(d)
                   for d in HARI):
                continue
            hasil = isi({}, tim)
            if hasil:
                return hasil
    return None


def valid(graf, jadwal):
    return (len(jadwal) == len(graf)
            and all(jadwal[u] != jadwal[v] for u in graf for v in graf[u])
            and all(HARI[v[0]] not in LIBUR.get(o, ()) for v, o in jadwal.items())
            and all(shift_hari_ini(o, v[0], jadwal) <= MAKS_SHIFT_HARI
                    for v, o in jadwal.items()))


def cetak(jadwal):
    print(f"\n{'Hari':6}" + "".join(f"{s:28}" for s in SHIFT))
    for h, nama in enumerate(HARI):
        sel = [",".join(sorted(o for v, o in jadwal.items() if v[:2] == (h, s)))
               for s in range(3)]
        print(f"{nama:6}" + "".join(f"{x:28}" for x in sel))


if __name__ == "__main__":
    graf = buat_graf()
    print(f"Simpul: {len(graf)}, sisi: {sum(map(len, graf.values())) // 2}")
    terbaik = None
    for nama, algo in [("Welch-Powell", welch_powell), ("DSATUR", dsatur),
                       ("Backtracking", backtracking)]:
        t = time.perf_counter()
        try:
            j = algo(graf)
        except TimeoutError:
            print(f"{nama:13}: kehabisan waktu")
            continue
        ms = (time.perf_counter() - t) * 1000
        if j is None:
            print(f"{nama:13}: gagal menemukan jadwal ({ms:.2f} ms)")
            continue
        assert valid(graf, j)
        beban = [list(j.values()).count(o) for o in set(j.values())]
        print(f"{nama:13}: {len(beban)} orang, beban {min(beban)}-{max(beban)} shift, {ms:.2f} ms")
        terbaik = j
    if terbaik:
        cetak(terbaik)