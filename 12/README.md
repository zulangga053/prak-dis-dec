# Laporan Praktikum Sistem Terdistribusi dan Terdesentralisasi

## Pertemuan 12 — Teknologi P2P (Peer-to-Peer)

### Identitas

- Nama: **Zul Ikhwanul Anggara**
- NIM: **255410043**
- Kelas: **Informatika-1**
- Tanggal Praktikum: **17 Desember 2026**

---

## 1. Tujuan

1. Memahami P2P sebagai arsitektur tanpa server pusat: tiap node jadi client sekaligus server.
2. Membuat komunikasi dua node dengan socket TCP, lalu menjelaskan bagian kode yang membuka port, menerima, dan mengirim pesan.
3. Menjalankan simulasi DHT ring, menjelaskan cara kerjanya, dan menyusun algoritma pencarian datanya.
4. Membaca metadata file `.torrent`, menjelaskan arti setiap baris keluaran, lalu mengubah program agar nama file menjadi argumen.

---

## 2. Dasar Teori

**P2P** adalah jaringan antar node yang terhubung langsung tanpa perantara server. Setiap node membuka port sendiri untuk menerima koneksi, dan juga membuka koneksi ke node lain untuk mengirim data. Karena itu tidak ada satu titik yang bisa dimatikan untuk melumpuhkan layanan, tetapi juga tidak ada pihak yang menjamin data selalu tersedia.

**Socket TCP** adalah ujung koneksi dua arah yang ditandai pasangan `(IP, port)`. Sisi penerima memanggil `bind()` → `listen()` → `accept()`, sisi pengirim memanggil `connect()`. Setelah tersambung, data dikirim dengan `sendall()` dan diterima dengan `recv()`.

**DHT (Distributed Hash Table)** menyimpan pasangan kunci-nilai pada banyak node tanpa satu node yang menyimpan semuanya. Nama node dan nama file di-hash menjadi ID, lalu dipetakan ke ruang lingkaran (ring). Data disimpan pada node pertama yang ID-nya lebih besar atau sama dengan ID kunci — aturan ini disebut _successor routing_.

**Torrent** membagi file besar menjadi potongan (_piece_) berukuran tetap, masing-masing diverifikasi dengan SHA-1 20 byte. File `.torrent` ditulis dalam format **bencode** dan berisi `announce` (tracker) serta `info` (nama, ukuran, ukuran piece, hash potongan). SHA-1 atas dictionary `info` yang di-bencode ulang disebut `info_hash`, yaitu identitas file di jaringan BitTorrent.

---

## 3. Alat dan Bahan

- MacBook Pro Apple Silicon, macOS 15.x
- Python 3.13.18 (`socket`, `threading`, `sys`, `hashlib`)
- Virtual environment dengan `bcoding==1.5` untuk membaca bencode
- File `FreeBSD-15.0-RELEASE-amd64-bootonly.iso.torrent` dari <https://fosstorrents.com/>
- Dua jendela terminal untuk pengujian chat
- Berkas praktikum di `12/src/`: `simple_chat.py`, `dht.py`, `read_torrent.py`, `requirements.txt`, dan file `.torrent`

---

## 4. Langkah Pengerjaan dan Penyelesaian Tugas

### 4.1 Koneksi antar node (chat P2P)

Program dijalankan di dua terminal, masing-masing membuka port berbeda dan saling menunjuk ke port pasangannya.

```bash
cd 12/src
python3 simple_chat.py
```

| Terminal | PORT LOKAL | IP TARGET | PORT TARGET |
| -------- | ---------- | --------- | ----------- |
| Node A   | 5001       | localhost | 5002        |
| Node B   | 5002       | localhost | 5001        |

![Node A: server di port 5001, menerima pesan dari Node B](images/01-chat-node-a.png)

![Node B: server di port 5002, menerima pesan dari Node A](images/02-chat-node-b.png)

#### Tugas 1 — jalankan program sehingga muncul chat antar node, bereksperimen, lalu capture hasilnya

Percobaan pertama saya mengisi IP TARGET dengan `192.168.1.10` dan `192.168.1.11`, bukan `localhost`. Hasilnya gagal dengan dua pesan berbeda: `[Errno 61] Connection refused` pada satu sisi dan `[Errno 60] Operation timed out` pada sisi lain. Dari situ terlihat bahwa program tidak bisa menemukan peer walaupun kodenya benar, karena alamat yang dituju bukan mesin yang menjalankan program.

Setelah IP TARGET diganti `localhost`, kedua node langsung terhubung. Node A mencetak `[SERVER] Terhubung dengan peer: ('127.0.0.1', …)` dan Node B mencetak `[CLIENT] Sukses terhubung!`. Pesan yang diketik di satu terminal muncul di terminal lain dengan awalan `[Peer]:`, dan percakapan berjalan dua arah pada satu koneksi TCP. Ketika Node A mengetik `keluar`, socket-nya ditutup dan Node B mencetak `[SERVER] Peer memutuskan koneksi.` — bukti bahwa penutupan koneksi terdeteksi oleh sisi pasangan lewat `recv()` yang mengembalikan data kosong.

Dari percobaan itu terlihat syarat koneksi ada tiga: port lokal dibuka oleh program, IP target benar, dan port target benar-benar sedang didengarkan oleh peer. Dua node di satu mesin tetap butuh port yang berbeda — kalau keduanya memakai 5001, proses kedua akan gagal melakukan `bind()` karena port sudah dipakai proses pertama.

#### Tugas 2 — jelaskan bagian program untuk membuka port, menerima, dan mengirim pesan

**a. Membuka port yang akan menerima dan mengirim pesan.** Ada dua socket di program ini karena tiap node berperan ganda. Socket penerima dibuat dengan `socket.socket(socket.AF_INET, socket.SOCK_STREAM)` — `AF_INET` berarti IPv4 dan `SOCK_STREAM` berarti TCP. Socket itu lalu ditempelkan ke port dengan `server_socket.bind(('0.0.0.0', port_saya))`; alamat `0.0.0.0` membuatnya menerima dari semua antarmuka, bukan hanya loopback. Setelah itu `server_socket.listen(1)` menyatakan socket siap menerima koneksi, dengan antrean satu koneksi. Socket pengirim dibuka lewat `client_socket.connect((ip_tujuan, port_tujuan))`, dan di titik itulah jalur keluar terbentuk.

**b. Menerima pesan.** Penerimaan dimulai saat `koneksi, alamat_peer = server_socket.accept()` mengambil satu koneksi yang masuk beserta alamat peer-nya. Setelah itu `data = koneksi.recv(1024)` membaca maksimal 1024 byte dari koneksi tersebut. Kalau `data` kosong (`if not data`), artinya peer menutup koneksi, dan loop berhenti. Isi pesan baru bisa dibaca setelah `data.decode('utf-8')`, karena `recv()` mengembalikan byte, bukan string. Seluruh proses ini berjalan di dalam `terima_pesan` yang dijalankan sebagai thread terpisah, sehingga node bisa menerima pesan sambil menunggu input pengguna.

**c. Mengirim pesan.** Pengiriman terjadi di `kirim_pesan`. Pesan diambil dari keyboard dengan `pesan = input()`, lalu dikirim dengan `client_socket.sendall(pesan.encode('utf-8'))`. `encode` mengubah string menjadi byte, dan `sendall` dipakai — bukan `send` — karena `send` hanya menjamin sebagian byte terkirim dan sisanya harus dikirim ulang secara manual. Loop berhenti kalau pengguna mengetik `keluar`, dan blok `finally` menutup socket supaya koneksi tidak menggantung.

---

### 4.2 Distributed Hash Table (DHT)

```bash
python3 dht.py
```

![Hasil simulasi DHT](images/03-dht-ring.png)

#### Tugas 1 — jalankan program

Program berjalan tanpa input. Tiga node dibuat dengan ID hasil hash, ring disusun, tiga file disimpan, lalu tiga pencarian dijalankan. Ring yang terbentuk: **Node C (92) → Node A (129) → Node B (217)**. Dua pencarian berhasil dan satu gagal karena datanya memang tidak pernah disimpan.

#### Tugas 2 — jelaskan apa yang dilakukan program

Program mensimulasikan DHT berbentuk ring dengan tiga node, seluruhnya di dalam satu proses (belum ada jaringan sungguhan). Alurnya:

1. Setiap nama node di-hash SHA-1, lalu diambil byte terakhirnya sebagai ID 8-bit sehingga nilainya 0–255. `Node A` menjadi 129, `Node B` 217, `Node C` 92.
2. `tambah_node` memasukkan node ke daftar lalu mengurutkannya berdasarkan ID, sehingga terbentuk ring berurutan.
3. `simpan_data` menghitung key dari nama file dengan cara yang sama, lalu mencari node pertama yang ID-nya ≥ key. File disimpan pada node itu di `penyimpanan_lokal`, dengan key sebagai kuncinya.
4. `cari_data` mengulang perhitungan yang sama. Karena hash bersifat deterministik, key yang dihasilkan selalu sama, sehingga pencarian langsung menuju node yang menyimpan file tersebut tanpa bertanya ke semua node.

Hasilnya: `tugas_jaringan.pdf` (key 115) dan `foto_makrab.jpg` (key 124) tersimpan di Node A karena key-nya berada di antara 92 dan 129. `source_code.py` (key 159) masuk Node B. Sedangkan `praktikum.py` (key 68) diarahkan ke Node C karena 68 lebih kecil dari ID terkecil, lalu gagal karena tidak ada yang menyimpannya.

#### Tugas 3 — bagaimana DHT dipakai untuk mencari data di node lain, dan algoritmanya

Inti pencariannya ada pada pemetaan key ke node penanggung jawab. Setiap node hanya perlu tahu susunan ring, bukan isi seluruh jaringan. Pencarian cukup menghitung key dari nama file, lalu melompat ke successor-nya; pemeriksaan isi hanya dilakukan di node itu.

```text
FUNGSI cari_data(nama_file):
    key ← int(hex_terakhir(SHA1(nama_file)), 16)      # 0..255
    target ← tidak ada

    untuk setiap node pada ring yang terurut menaik:
        jika node.id >= key:
            target ← node
            berhenti

    jika target masih kosong:                          # key melewati node terbesar
        target ← node pertama pada ring                 # wrap-around

    jika key ada pada target.penyimpanan_lokal:
        kembalikan isi data
    selain itu:
        kembalikan "data tidak ditemukan"
```

Pada jaringan nyata, langkah "untuk setiap node" tidak dilakukan sekaligus. Node hanya mengenal beberapa node lain, lalu meneruskan permintaan ke node yang ID-nya lebih dekat ke key sampai successor ditemukan. Karena itu DHT tetap bisa mencari data tanpa satu node pun yang menyimpan seluruh peta jaringan.

---

### 4.3 Membaca metadata torrent (versi modul)

Dependensi dipasang di dalam virtual environment supaya Python sistem tidak tercemar:

```bash
cd 12/src
uv venv .venv
uv pip install --python .venv/bin/python -r requirements.txt
```

Versi modul memakai nama file yang ditulis langsung di dalam kode:

```python
if __name__ == "__main__":
    baca_metadata_torrent("FreeBSD-15.0-RELEASE-amd64-bootonly.iso.torrent")
```

Karena nama file sudah tertanam, program dijalankan tanpa argumen:

```bash
source .venv/bin/activate
python read_torrent.py
```

![Versi modul: nama file hard-code, dijalankan tanpa argumen](images/05-torrent-tanpa-argumen.png)

#### Tugas 1 — jalankan program

Program mencetak enam baris: judul, URL tracker, nama file, ukuran file, ukuran piece, info hash, dan jumlah potongan. Tidak ada input yang diminta karena nama file sudah ditentukan di dalam kode.

#### Tugas 2 — jelaskan mengapa keluarannya seperti itu

File `.torrent` bukan teks biasa, melainkan struktur bencode. Karena itu pembacaan memakai `bcoding.bdecode()`, yang mengubah isi file menjadi dictionary Python; dari situ field diambil dengan `.get()`. Arti setiap baris:

1. `[TRACKER URL]` berasal dari field `announce`, yaitu alamat tracker yang menyimpan daftar peer. Di file ini formatnya UDP (`udp://fosstorrents.com:6969/announce`).
2. `[NAMA FILE]` dan `[UKURAN FILE]` berasal dari `info['name']` dan `info['length']`. Karena tidak ada field `files`, torrent ini berisi satu file, bukan direktori.
3. `[UKURAN PIECE]` adalah `info['piece length']` = 262 144 byte. Ukuran ini menentukan jumlah potongan: 556 255 232 / 262 144 = 2 121,9 → dibulatkan ke atas menjadi 2 122, dan potongan terakhir tidak penuh.
4. `[INFO HASH]` dihitung dengan men-_bencode_ ulang dictionary `info` lalu di-SHA-1. Hasilnya `f9abad3a…d0ae5`, yaitu identitas file di jaringan BitTorrent.
5. `[TOTAL PIECES]` dihitung `len(info['pieces']) // 20`, karena `pieces` adalah gabungan hash SHA-1 tiap potongan yang masing-masing panjangnya 20 byte. Panjang totalnya 42 440 byte, sehingga hasilnya 2 122 potongan — cocok dengan perhitungan dari ukuran file.

#### Tugas 3 — ubah agar nama file menjadi argumen

Bagian akhir program diganti memakai `sys.argv`:

```python
import sys

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Pemakaian: python {sys.argv[0]} namafile.torrent")
        sys.exit(1)

    baca_metadata_torrent(sys.argv[1])
```

`sys.argv[0]` adalah nama skrip dan `sys.argv[1]` argumen pertama. Kalau jumlahnya bukan 2, program menolak jalan dan keluar dengan status 1. Pengujian dilakukan dua kali:

```bash
python read_torrent.py namafile.torrent
python read_torrent.py FreeBSD-15.0-RELEASE-amd64-bootonly.iso.torrent
```

Percobaan pertama menghasilkan `Gagal: File .torrent tidak ditemukan. Pastikan path benar.` Itu bukti nama file benar-benar diambil dari argumen — pada versi modul, argumen diabaikan dan hasilnya tetap metadata FreeBSD. Percobaan kedua menghasilkan metadata lengkap seperti pada Tugas 2 di atas.

![Versi tugas: nama file dari argumen](images/04-torrent-argv.png)

---

## 5. Hasil Praktikum

### 5.1 Chat P2P

| Sisi   | Port | Hasil |
| ------ | ---- | ----- |
| Node A | 5001 | `[SERVER] Terhubung dengan peer: ('127.0.0.1', …)`, menerima semua pesan Node B |
| Node B | 5002 | `[CLIENT] Sukses terhubung!`, menerima semua pesan Node A |

Percakapan dua arah berjalan pada satu koneksi, dan penutupan koneksi dari satu sisi terdeteksi oleh sisi lain.

### 5.2 Simulasi DHT

| Node   | ID  | Isi penyimpanan lokal |
| ------ | --- | --------------------- |
| Node C | 92  | — |
| Node A | 129 | `tugas_jaringan.pdf` (key 115), `foto_makrab.jpg` (key 124) |
| Node B | 217 | `source_code.py` (key 159) |

| File | Key | Node tujuan | Hasil |
| ---- | --- | ----------- | ----- |
| `tugas_jaringan.pdf` | 115 | Node A (129) | Sukses |
| `source_code.py` | 159 | Node B (217) | Sukses |
| `praktikum.py` | 68 | Node C (92) | Gagal, data tidak ada |

### 5.3 Metadata torrent

| Field | Nilai |
| ----- | ----- |
| Tracker | `udp://fosstorrents.com:6969/announce` |
| Nama file | `FreeBSD-15.0-RELEASE-amd64-bootonly.iso` |
| Ukuran file | 556 255 232 bytes |
| Ukuran piece | 262 144 bytes |
| Info hash | `f9abad3a1b4956e7545d27e010af8faa416d0ae5` |
| Total pieces | 2 122 potongan |

---

## 6. Analisis

### 6.1 Kenapa `localhost`, bukan `192.168.1.10`

Dua pesan error pada percobaan pertama sebenarnya memberi informasi berbeda. `[Errno 61] Connection refused` berarti ada host yang menjawab tetapi port tujuannya tidak ada yang mendengarkan, sedangkan `[Errno 60] Operation timed out` berarti host-nya tidak menjawab sama sekali. Keduanya menunjukkan masalah ada di alamat tujuan, bukan di kode.

Setelah target diganti `localhost`, peer yang tercetak adalah `('127.0.0.1', …)`. Ini memperlihatkan bahwa socket mengidentifikasi koneksi dengan pasangan IP dan port, dan dua proses di satu mesin pun tetap berkomunikasi lewat tumpukan TCP yang sama.

### 6.2 Kenapa satu program bisa jadi client dan server

Yang membuat `simple_chat.py` disebut P2P bukan sekadar dua program terhubung, tetapi keduanya menjalankan kode yang sama dan sama-sama membuka port. Tidak ada pihak yang hanya melayani atau hanya meminta.

Konsekuensinya terlihat pada detail kecil: `listen(1)` membatasi antrean satu koneksi, `accept()` hanya dipanggil sekali sehingga satu node melayani satu peer, dan thread server dibuat `daemon` agar program bisa berhenti. Keterbatasan nyatanya bukan di kode, tetapi di jaringan: di balik NAT, port tidak terbuka dari luar sehingga koneksi harus dimulai dari dalam atau butuh relay. Karena praktikum di `localhost`, masalah itu tidak muncul.

### 6.3 Membaca hasil DHT

Hasil pencarian memperlihatkan inti _successor routing_. Key 115 dan 124 sama-sama jatuh di antara Node C (92) dan Node A (129), jadi keduanya menumpuk di Node A. Key 159 melewati Node A dan berhenti di Node B. Key 68 lebih kecil dari ID terkecil sehingga berputar ke Node C.

Yang penting: pencarian hanya memeriksa **satu** node, bukan seluruh jaringan. Itu manfaat DHT — biaya pencarian tidak tumbuh sebanding jumlah node. Tapi ada tiga kelemahan yang jujur harus disebut:

1. ID hanya 8 bit (0–255), jadi dua nama file berbeda mudah bertabrakan dan saling menimpa di penyimpanan.
2. Tidak ada replikasi. Satu key hanya ada di satu node; kalau node itu mati, datanya hilang.
3. Pencarian masih linear O(N) karena memindai daftar node satu per satu. Chord memakai _finger table_ untuk menurunkannya jadi O(log N).

Jadi simulasi ini tepat sebagai model konsep, belum cukup sebagai DHT yang tahan gagal.

### 6.4 Angka pada metadata torrent

Angka pada keluaran bisa diperiksa silang dan hasilnya konsisten: 556 255 232 ÷ 262 144 = 2 121,9 → 2 122 potongan, sama dengan 42 440 ÷ 20 = 2 122. Potongan terakhir berukuran 247 808 byte, bukan 262 144, dan itu normal.

`info_hash` bersifat deterministik: selama dictionary `info` sama, hash-nya sama. Mengubah satu byte saja pada `info` akan mengubah identitas file di seluruh jaringan, dan itulah sebabnya verifikasi potongan memakai hash, bukan nama file.

### 6.5 Efek perubahan ke `sys.argv`

Perubahannya kecil, tetapi mengubah cara pakai program: satu skrip kini bisa dipakai untuk torrent mana pun tanpa mengedit kode. Versi lama mengabaikan argumen sepenuhnya, sehingga uji "dengan argumen" tetap berhasil dan bisa menyesatkan. Versi baru memakai `sys.argv[1]`, dan perbedaannya terbukti dari dua percobaan: argumen salah menghasilkan pesan file tidak ditemukan, argumen benar menghasilkan metadata.

Penanganan errornya jadi dua lapis: jumlah argumen salah ditangani sebelum fungsi dipanggil (keluar dengan status 1), sedangkan file tidak ditemukan ditangani di dalam `try` karena baru ketahuan saat `open()`. Satu hal yang belum ditangani adalah path berisi spasi; di shell path seperti itu harus dikutip agar tidak terpecah jadi beberapa argumen.

### 6.6 Hubungan chat, DHT, dan torrent

Tiga sub modul ini sebenarnya tiga lapisan dari satu tujuan. Chat membuktikan koneksi langsung antar node. DHT membuktikan pencarian lokasi data tanpa server pusat. Torrent memakai keduanya: `info_hash` menjadi kunci di DHT, dan nilai yang disimpan adalah daftar peer yang punya file. Karena itu torrent bisa berjalan tanpa tracker, dan magnet link bisa bekerja tanpa file `.torrent`.

---

## 7. Kendala dan Solusi

| Kendala | Solusi |
| ------- | ------ |
| Chat gagal konek: `[Errno 61] Connection refused` dan `[Errno 60] Operation timed out` | IP target diisi `192.168.1.10`/`192.168.1.11` yang bukan mesin praktikum. Diganti `localhost` karena kedua node ada di satu mesin |
| Muncul `<stdin> TextIOWrapper name='<stderr>' mode='w' …` pada output | Bug modul: `print(sys.stderr, "…")` mencetak objek, bukan mengirim ke stderr. Diganti `print("…", file=sys.stderr)` pada 7 baris |
| `ModuleNotFoundError: No module named 'bcoding'` saat memakai `python` biasa | `bcoding` hanya terpasang di `.venv`. Solusinya `source .venv/bin/activate` lalu `python read_torrent.py …`, atau pakai `.venv/bin/python` |
| Versi modul mengabaikan argumen, sehingga uji "dengan argumen" tetap berhasil | Bagian akhir diganti memakai `sys.argv[1]` dan pemeriksaan jumlah argumen, sesuai Tugas 3 |
| Pesan peer bisa hilang bila satu sisi langsung mengetik `keluar` | Thread server bersifat `daemon`, program berakhir cepat. Diberi jeda sebelum `keluar` agar pesan sempat diterima dan tercetak |

---

## 8. Kesimpulan

1. P2P menghilangkan server pusat: setiap node membuka port sendiri dan sekaligus menjadi client. Dibuktikan dengan dua node yang saling kirim dan terima pesan pada satu koneksi TCP.
2. Tiga bagian komunikasi ada pada `socket()`/`bind()`/`listen()` untuk membuka port, `accept()`/`recv()` untuk menerima, dan `connect()`/`sendall()` untuk mengirim.
3. Koneksi gagal bukan karena kodenya salah, tetapi karena IP target salah. Pada satu mesin target yang benar `localhost`; `Errno 61` berarti port tertutup, `Errno 60` berarti host tidak menjawab.
4. DHT memetakan nama file ke ID 8-bit hasil SHA-1 lalu menyimpannya pada node successor. Pencarian hanya diarahkan ke satu node, termasuk aturan berputar ke node pertama saat key lebih kecil dari ID terkecil.
5. Simulasi DHT pada modul masih terbatas: ID 8 bit rawan tabrakan, tanpa replikasi sehingga data hilang bila node mati, dan pencarian masih O(N).
6. File `.torrent` adalah struktur bencode. `info_hash` dihitung dari `info` yang di-bencode ulang lalu di-SHA-1, dan nilai itu menjadi identitas file di jaringan.
7. Angka pada keluaran torrent konsisten: 556 255 232 byte dengan piece 262 144 byte menghasilkan 2 122 potongan, sama dengan panjang `pieces` (42 440 byte) dibagi 20.
8. Perubahan ke `sys.argv` membuat program fleksibel tanpa mengedit kode, sekaligus menangani dua jenis kesalahan berbeda: jumlah argumen salah dan file tidak ditemukan.
9. Chat, DHT, dan torrent adalah tiga lapisan dari satu tujuan: koneksi antar node, penemuan lokasi data tanpa server pusat, dan pertukaran file besar antar peer.

---

## 9. Referensi

1. Modul 12 — _Teknologi P2P (Peer-to-Peer)_, Praktikum Sistem Terdistribusi dan Terdesentralisasi, Prodi Informatika, Universitas Teknologi Digital Indonesia. Penulis: Dr. Bambang Purnomosidi D. P.
2. Python Docs — `socket` — <https://docs.python.org/3/library/socket.html>
3. Python Docs — `threading` — <https://docs.python.org/3/library/threading.html>
4. Python Docs — `sys.argv` — <https://docs.python.org/3/library/sys.html#sys.argv>
5. Stoica, I. et al. — _Chord: A Scalable Peer-to-peer Lookup Service for Internet Applications_, SIGCOMM 2001.
6. Maymounkov, P. & Mazières, D. — _Kademlia: A Peer-to-peer Information System Based on the XOR Metric_, IPTPS 2002.
7. BEP 3 — _The BitTorrent Protocol Specification_ — <https://www.bittorrent.org/beps/bep_0003.html>
8. BEP 5 — _DHT Protocol_ — <https://www.bittorrent.org/beps/bep_0005.html>
9. FOSS Torrents — <https://fosstorrents.com/>
10. Paket `bcoding` — <https://pypi.org/project/bcoding/>
