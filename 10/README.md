# Laporan Praktikum Sistem Terdistribusi dan Terdesentralisasi

## Pertemuan 10 — Data Terdistribusi dengan YugabyteDB

### Identitas

- Nama: **Zul Ikhwanul Anggara**
- NIM: **255410043**
- Kelas: **Informatika-1**
- Tanggal praktikum: **3 Desember 2026**

---

## 1. Tujuan

1. Memahami konsep data terdistribusi dan bagaimana replikasi dipakai untuk mencapai skalabilitas serta _high availability_.
2. Mampu memasang dan menjalankan YugabyteDB versi LTS sebagai klaster tiga node pada satu mesin.
3. Mampu mengatur _data placement_ dengan _fault tolerance_ tingkat zona sehingga klaster tahan terhadap kegagalan satu zona.
4. Mampu membuktikan mekanisme _sharding_ YugabyteDB, baik _range sharding_ maupun _hash sharding_, melalui jumlah tablet dan keluaran `EXPLAIN (ANALYZE, DIST, COSTS OFF)`.
5. Mampu menjelaskan perbedaan perilaku pembacaan data antara tabel yang di-_split_ berdasarkan rentang kunci dan tabel yang di-_shard_ berdasarkan hash.
6. Mengambil minimal satu sertifikasi gratis dari Yugabyte University sebagai bukti pemahaman materi.

---

## 2. Dasar Teori

### 2.1 Data terdistribusi

Data terdistribusi berarti data tidak disimpan pada satu mesin saja, melainkan dipecah dan disebar ke beberapa node. Tujuannya dua: **skalabilitas** (beban baca/tulis dibagi ke banyak mesin) dan **ketersediaan** (kehilangan satu mesin tidak membuat layanan berhenti). Konsekuensinya, sistem harus menyelesaikan dua masalah yang tidak ada pada basis data tunggal, yaitu menentukan di node mana sebuah baris disimpan, dan menjaga konsistensi antar replika ketika terjadi kegagalan.

YugabyteDB memilih pendekatan _distributed SQL_: antarmuka dan semantiknya mengikuti PostgreSQL (SQL, transaksi ACID), tetapi penyimpanan dan konsensusnya terdistribusi. Bagian SQL ditangani oleh YSQL, sedangkan penyimpanan dokumen dan replikasinya ditangani DocDB dengan konsensus Raft.

### 2.2 Tablet dan replikasi

Tabel tidak disebar per baris secara langsung, melainkan dipotong menjadi **tablet**. Pemetaan baris ke tablet bersifat deterministik berdasarkan _primary key_, sehingga untuk kunci tertentu sistem bisa langsung menuju tablet yang tepat tanpa memeriksa seluruh tabel.

Setiap tablet disimpan sebagai beberapa **replika** pada node berbeda, dengan satu replika bertindak sebagai _leader_ dan sisanya _follower_. Jumlah replika disebut _replication factor_ (RF). RF 3 berarti setiap tablet punya tiga salinan, dan penulisan dianggap berhasil bila mayoritas replika menyetujuinya. Skema ini yang membuat klaster tetap melayani permintaan meski satu node hilang.

### 2.3 Range sharding dan hash sharding

Ada dua cara memetakan kunci ke tablet:

- **Range sharding** memakai urutan nilai kunci. `id` 1–3 masuk satu tablet, 4–6 masuk tablet berikutnya, dan seterusnya. Cara ini memungkinkan _partition pruning_: query `WHERE id BETWEEN 4 AND 5` hanya menyentuh tablet yang memuat rentang tersebut. Kelemahannya, penulisan dengan kunci yang selalu naik (misalnya timestamp) menumpuk di tablet terakhir sehingga terjadi _hotspot_.
- **Hash sharding** memakai nilai hash dari kunci. Distribusi baris menjadi lebih merata karena urutan nilai asli tidak lagi berkorelasi dengan urutan tablet. Sebaliknya, query rentang kehilangan manfaatnya: `id BETWEEN 4 AND 5` bisa berada di tablet mana saja, sehingga pembacaan harus menyentuh banyak tablet.

### 2.4 Fault domain dan zona

_Fault tolerance_ menentukan kegagalan apa yang masih bisa ditanggung klaster. Pada tingkat **zone**, replika dari tablet yang sama dijamin tidak menempati zona yang sama. Dengan RF 3 dan tiga zona (`us-east-2a`, `us-east-2b`, `us-east-2c`), satu zona boleh mati seluruhnya dan data tetap tersedia dari dua zona lainnya. Kalau semua node diletakkan pada satu zona, klaster hanya tahan kegagalan satu _node_, bukan satu zona.

### 2.5 `EXPLAIN (ANALYZE, DIST)`

YugabyteDB menambahkan metrik penyimpanan pada keluaran `EXPLAIN`, antara lain:

| Metrik                              | Arti                                                              |
| ----------------------------------- | ----------------------------------------------------------------- |
| `Storage Table Read Requests`       | jumlah permintaan baca yang dikirim ke lapisan penyimpanan        |
| `Storage Table Read Ops`            | jumlah operasi baca per segmen/tablet yang benar-benar dieksekusi |
| `Storage Table Rows Scanned`        | jumlah baris yang dibaca dari penyimpanan                         |
| `Storage Table Read Execution Time` | waktu yang dihabiskan di lapisan penyimpanan                      |

`Storage Table Rows Scanned` adalah bukti paling langsung untuk melihat apakah pembacaan sudah terarah ke baris yang dibutuhkan atau masih membaca seluruh tabel.

---

## 3. Alat dan Bahan

- MacBook Pro Apple Silicon (arm64), macOS 15.8.3, RAM 16 GB
- Docker Desktop 4.x dengan mesin Linux 8 vCPU / 7,75 GiB
- YugabyteDB **LTS 2025.2.9.1-b3** (image `yugabytedb/yugabyte:2025.2.9.1-b3`, basis AlmaLinux 8.10, Python 3.11.13)
- Docker Compose v5.8.1
- `ysqlsh` dan `yb-admin` dari dalam image (tidak perlu instalasi terpisah)
- Peramban web untuk UI `http://localhost:15433` dan Yugabyte University
- Berkas pendukung: `10/src/docker-compose.yml` dan `10/src/lab.sql`

---

## 4. Langkah Pengerjaan

### 4.1 Memilih versi dan menyiapkan lingkungan Linux

Modul meminta YugabyteDB versi **LTS**, bukan STS, karena LTS lebih menekankan stabilitas. Saya membuka `https://download.yugabyte.com` dan memastikan pilihan LTS aktif; versi LTS terbaru saat praktikum adalah `2025.2.9.1-b3`.

![Halaman unduh YugabyteDB dengan pilihan LTS](images/01-halaman-download-yugabyte-lts.png)

Modul ditulis untuk Linux (native atau WSL) dan meminta tiga hal yang tidak ada di macOS: `post_install.sh`, berkas `/etc/security/limits.conf`, serta banyak alamat loopback (`127.0.0.2`, `127.0.0.3`). Karena WSL tidak tersedia di macOS dan saya tidak ingin memakai mesin virtual penuh, saya memilih container Linux sebagai pengganti host Linux. Setiap node menjadi satu container, sehingga tiap node mendapat alamat IP sendiri dan batas _file descriptor_ diatur lewat Compose, bukan lewat `limits.conf`.

Sebelum membangun klaster, saya pastikan image benar-benar berjalan di Linux dan limitnya memadai:

```bash
docker run --rm yugabytedb/yugabyte:2025.2.9.1-b3 bash -lc \
  'head -2 /etc/os-release; echo "nofile: $(ulimit -n)"; python3 --version'
```

Keluaran: `AlmaLinux 8.10`, `nofile: 1048576`, `Python 3.11.13`. Angka `nofile` ini setara dengan nilai `1048576` yang diminta modul pada `limits.conf`.

![Verifikasi lingkungan Linux dan limit file](images/02-verifikasi-linux-dan-ulimit.png)

### 4.2 Menyusun definisi klaster tiga node

Klaster didefinisikan di `10/src/docker-compose.yml`. Tiga node memakai zona berbeda supaya konsep _fault domain_ bisa diuji, dan hanya node1 yang membuka port ke macOS karena node2/node3 diakses lewat jaringan internal Compose.

```yaml
services:
  node1:
    image: yugabytedb/yugabyte:2025.2.9.1-b3
    command:
      - bash
      - -lc
      - >
        bin/yugabyted start --daemon=false
        --advertise_address=$$(hostname -I | cut -d' ' -f1)
        --base_dir=/home/yugabyte/var
        --cloud_location=aws.us-east-2.us-east-2a
        --master_flags="memory_limit_hard_bytes=536870912"
        --tserver_flags="memory_limit_hard_bytes=1073741824"
    ports: ["5433:5433", "9042:9042", "15433:15433"]
```

Dua node lain identik, hanya berbeda `--cloud_location` (`us-east-2b`, `us-east-2c`) dan ditambah `--join=node1`. Ada tiga hal yang saya tentukan secara sadar setelah percobaan pertama gagal:

1. `--advertise_address` diisi IP container, bukan dibiarkan default. Tanpa ini YugabyteDB hanya mendengarkan `127.0.0.1` sehingga node lain tidak bisa bergabung.
2. `--base_dir` diisi eksplisit `/home/yugabyte/var`, sesuai titik pasang volume. Tanpa ini data tersimpan di `/root/var` di luar volume.
3. Batas memori per node diturunkan. Docker Desktop di mesin ini hanya memberi 7,75 GiB, sedangkan default YugabyteDB mengambil porsi besar dari memori host.

Selain itu, node2 dan node3 dijalankan **berurutan**: node2 menunggu node1 sehat, node3 menunggu node2 sehat. Alasannya dijelaskan pada bagian 7.

### 4.3 Menjalankan klaster

```bash
cd 10/src
docker compose up -d --wait
docker compose ps
```

![Klaster tiga node berjalan](images/03-docker-compose-up.png)

Status tiap node diperiksa dengan `--base_dir` yang sama seperti saat start; tanpa parameter itu `yugabyted status` akan menjawab "not running" karena ia mencari data di direktori default.

```bash
docker exec -it yb-lab-node1-1 bin/yugabyted status --base_dir=/home/yugabyte/var
docker exec -it yb-lab-node2-1 bin/yugabyted status --base_dir=/home/yugabyte/var
docker exec -it yb-lab-node3-1 bin/yugabyted status --base_dir=/home/yugabyte/var
```

![Status node 1](images/04-status-node1.png)

![Status node 2](images/05-status-node2.png)

![Status node 3](images/06-status-node3.png)

Setelah ketiga node bergabung, `Replication Factor` berubah dari 1 menjadi **3**. Distribusi node dicek lewat `yb_servers()`:

![Tiga node pada tiga zona berbeda](images/07-yb-servers-tiga-zone.png)

Hasilnya tiga baris dengan zona `us-east-2a`, `us-east-2b`, dan `us-east-2c`, masing-masing satu node.

### 4.4 Mengatur data placement per zona

```bash
docker exec -it yb-lab-node1-1 bin/yugabyted configure data_placement \
  --base_dir=/home/yugabyte/var --fault_tolerance=zone
```

Keluaran perintah ini menyatakan `Configuration successful` dan `Primary Cluster can survive at most any 1 availability zone failure`.

![Konfigurasi fault tolerance tingkat zona](images/08-configure-data-placement-zone.png)

### 4.5 Memeriksa klaster melalui UI

Halaman `http://localhost:15433` menampilkan ringkasan klaster: tiga node aktif, RF 3, dan tiga zona.

![Dashboard YugabyteDB pada port 15433](images/09-ui-dashboard-15433.png)

![Daftar node dan tablet pada UI](images/10-ui-nodes-tablets.png)

### 4.6 Membuat tabel dengan range sharding

Tabel `user_range` dipecah menjadi empat tablet dengan batas kunci 3, 6, dan 9:

```sql
CREATE TABLE user_range (id INT, name VARCHAR, PRIMARY KEY (id ASC))
  SPLIT AT VALUES ((3), (6), (9));

INSERT INTO user_range SELECT g, 'user-' || g FROM generate_series(1, 12) g;
```

![Pembuatan tabel user_range dengan SPLIT](images/11-range-create-table-split.png)

Jumlah tablet tidak cukup diperiksa lewat `yb_local_tablets` saja, karena tabel sistem itu hanya menampilkan tablet yang di-host node lokal. Pemeriksaan yang benar adalah lewat master:

```bash
docker exec -it yb-lab-node1-1 bin/yb-admin -master_addresses node1:7100 \
  list_tablets ysql.yugabyte user_range
```

Keluaran menunjukkan empat tablet dengan rentang `[<start>,3)`, `[3,6)`, `[6,9)`, dan `[9,<end>)`, dan _leader_-nya tersebar di tiga node berbeda (`172.18.0.2`, `172.18.0.3`, `172.18.0.4`).

![Jumlah dan rentang tablet tabel user_range](images/12-range-jumlah-tablet.png)

### 4.7 Menguji pembacaan tabel range

Tiga query diuji: seluruh baris, satu baris, dan rentang.

```sql
EXPLAIN (ANALYZE, DIST, COSTS OFF) SELECT * FROM user_range;
EXPLAIN (ANALYZE, DIST, COSTS OFF) SELECT * FROM user_range WHERE id = 1;
EXPLAIN (ANALYZE, DIST, COSTS OFF) SELECT * FROM user_range WHERE id > 2 AND id < 6;
```

![EXPLAIN pembacaan seluruh baris pada tabel range](images/13-range-explain-semua-baris.png)

![EXPLAIN pembacaan satu baris pada tabel range](images/14-range-explain-satu-baris.png)

![EXPLAIN pembacaan rentang pada tabel range](images/15-range-explain-range-baris.png)

### 4.8 Membuat tabel dengan hash sharding

```sql
CREATE TABLE user_hash (id INT, name VARCHAR, PRIMARY KEY (id HASH));
INSERT INTO user_hash SELECT g, 'user-' || g FROM generate_series(1, 12) g;
```

![Pembuatan tabel user_hash dengan primary key HASH](images/16-hash-create-table-insert.png)

Tabel ini terbentuk dengan satu tablet, berbeda dengan tabel range yang dipecah manual menjadi empat.

![Jumlah tablet tabel user_hash](images/17-hash-jumlah-tablet.png)

### 4.9 Menguji pembacaan tabel hash

Query yang dipakai sama persis dengan tabel range, supaya perbandingannya adil.

```sql
EXPLAIN (ANALYZE, DIST, COSTS OFF) SELECT * FROM user_hash;
EXPLAIN (ANALYZE, DIST, COSTS OFF) SELECT * FROM user_hash WHERE id = 1;
EXPLAIN (ANALYZE, DIST, COSTS OFF) SELECT * FROM user_hash WHERE id > 2 AND id < 6;
```

![EXPLAIN pembacaan seluruh baris pada tabel hash](images/18-hash-explain-semua-baris.png)

![EXPLAIN pembacaan satu baris pada tabel hash](images/19-hash-explain-satu-baris.png)

![EXPLAIN pembacaan rentang pada tabel hash](images/20-hash-explain-range-baris.png)

### 4.10 Mematikan klaster

```bash
docker exec -it yb-lab-node1-1 bin/yugabyted stop --base_dir=/home/yugabyte/var
docker compose down
```

`docker compose down` mematikan container tetapi menyimpan volume data; `docker compose down -v` dipakai hanya bila ingin mengulang dari keadaan kosong.

![Mematikan klaster YugabyteDB](images/21-shutdown-yugabyted.png)

### 4.11 Mengambil sertifikasi Yugabyte University

Saya mendaftar di `https://university.yugabyte.com/`, mempelajari materi _YugabyteDB Fundamentals_, lalu mengikuti ujian daring. Ujian dapat diulang dan tidak berbayar. Kredensial yang diperoleh adalah **Administrator: Fundamentals Exam** dari Yugabyte University, terbit atas nama Zul Ikhwanul Anggara.

- Halaman kredensial: <https://certificates.yugabyte.com/5632e9bc-4650-4f2b-8ef4-af9eaec7854f>

![Halaman kredensial Administrator Fundamentals Exam](images/22-credential-net-sertifikat.png)

![Badge sertifikat YugabyteDB Fundamentals Administrator](images/23-sertifikat-yugabyte-university.png)

---

## 5. Hasil Praktikum

1. Klaster tiga node berjalan pada satu mesin dengan status `Running` dan YSQL `Ready` di ketiga node.
2. `Replication Factor` bernilai **3** dan `yb_servers()` mengembalikan tiga node pada zona `us-east-2a`, `us-east-2b`, dan `us-east-2c`.
3. `yugabyted configure data_placement --fault_tolerance=zone` berhasil, dengan keterangan klaster mampu bertahan terhadap kegagalan satu zona.
4. UI klaster pada `http://localhost:15433` menampilkan tiga node aktif dengan RF 3.
5. Tabel `user_range` terpecah menjadi **4 tablet** dengan batas `[<start>,3)`, `[3,6)`, `[6,9)`, `[9,<end>)`; _leader_ keempat tablet tersebar di tiga node.
6. Tabel `user_hash` terbentuk dengan **1 tablet**.
7. Hasil `EXPLAIN (ANALYZE, DIST, COSTS OFF)` untuk tabel range:

   | Query               | Plan         | Read Requests | Read Ops | Rows Scanned | Baris hasil |
   | ------------------- | ------------ | ------------- | -------- | ------------ | ----------- |
   | seluruh baris       | `Seq Scan`   | 2             | 4        | 12           | 12          |
   | `id = 1`            | `Index Scan` | 1             | 1        | 1            | 1           |
   | `id > 2 AND id < 6` | `Index Scan` | 1             | 2        | 3            | 3           |

8. Hasil `EXPLAIN (ANALYZE, DIST, COSTS OFF)` untuk tabel hash:

   | Query               | Plan         | Read Requests | Read Ops | Rows Scanned | Baris hasil |
   | ------------------- | ------------ | ------------- | -------- | ------------ | ----------- |
   | seluruh baris       | `Seq Scan`   | 1             | 1        | 12           | 12          |
   | `id = 1`            | `Index Scan` | 1             | 1        | 1            | 1           |
   | `id > 2 AND id < 6` | `Seq Scan`   | 1             | 1        | **12**       | 3           |

9. Sertifikasi **Administrator: Fundamentals Exam** dari Yugabyte University berhasil diperoleh dan kredensialnya dapat diverifikasi publik.

Seluruh bukti pengerjaan dilampirkan pada bagian 4 (gambar 01–23).

---

## 6. Analisis

### 6.1 Membaca angka `EXPLAIN`

Angka yang paling menjelaskan perilaku _sharding_ adalah `Storage Table Rows Scanned` dan `Storage Table Read Ops`. Rows Scanned menunjukkan berapa baris yang benar-benar dibaca dari penyimpanan, sedangkan Read Ops menunjukkan berapa operasi per segmen/tablet yang dieksekusi.

Pada tabel range dengan empat tablet, query seluruh baris mencatat **4 Read Ops**. Ini masuk akal: `Seq Scan` memang menyapu semua tablet. Query `id = 1` hanya mencatat **1 Read Ops** dan 1 baris, karena `id = 1` pasti berada pada tablet `[<start>,3)`. Query `id > 2 AND id < 6` mencatat **2 Read Ops** dengan 3 baris terbaca. Dua operasi itu bukan kebetulan: baris 3 berada di tablet pertama, sedangkan baris 4 dan 5 berada di tablet `[3,6)`, jadi pembacaan melewati batas tablet dan hanya dua tablet yang tersentuh, bukan empat.

Pada tabel hash, ketiga query memperlihatkan pola berbeda. Query seluruh baris membaca 12 baris dengan 1 Read Ops karena tabelnya hanya punya satu tablet. Query `id = 1` tetap efisien (1 baris) karena hash bisa dihitung langsung sehingga baris dengan kunci itu diketahui lokasinya. Namun query `id > 2 AND id < 6` berubah menjadi `Seq Scan` dengan **12 baris terbaca** meski hasil akhirnya hanya 3 baris. Predikatnya turun menjadi `Storage Filter`, artinya penyaringan terjadi setelah data dibaca, bukan saat menentukan tablet. Inilah bukti bahwa hash sharding tidak bisa melakukan _pruning_ berdasarkan rentang nilai: urutan hash tidak berkorelasi dengan urutan `id`.

### 6.2 Konsekuensi pemilihan strategi sharding

Dari dua percobaan di atas, pemilihan strategi bukan soal mana yang lebih baik, tetapi soal pola akses:

- Tabel range cocok untuk data yang sering dibaca per rentang, misalnya transaksi per tanggal, log per waktu, atau data per wilayah yang diurutkan. Selama `SPLIT AT VALUES` dipilih sesuai pola query, pembacaan hanya menyentuh tablet yang relevan.
- Tabel hash cocok untuk penulisan yang datang bersamaan dengan kunci acak atau berurutan, karena distribusinya merata sehingga tidak ada satu tablet yang selalu menjadi sasaran. Harga yang dibayar adalah hilangnya efisiensi query rentang.

Catatan kritis: modul menyebut query pada tabel yang di-_split_ akan "lebih cepat". Pada praktikum ini datanya hanya 12 baris dan seluruhnya sudah berada di cache, sehingga `Execution Time` keduanya sama-sama di bawah 1 ms dan tidak bisa dipakai untuk membandingkan performa. Yang bisa dibandingkan adalah **jumlah baris dan jumlah tablet yang dibaca**, karena itu properti struktural, bukan efek cache. Perbandingan waktu baru akan terasa pada data besar ketika satu tablet berisi jutaan baris.

### 6.3 Replikasi, zona, dan keseimbangan leader

Walaupun hanya satu mesin fisik, klaster tetap memperlihatkan perilaku terdistribusi yang sebenarnya. `list_tablets` menunjukkan _leader_ keempat tablet berada di node yang berbeda-beda, bukan menumpuk di node1. Ini adalah _leader balancing_ oleh master. Dengan `--fault_tolerance=zone`, replika dari tablet yang sama tidak boleh berada di zona yang sama, sehingga kehilangan satu zona hanya menghilangkan satu dari tiga replika dan klaster tetap memiliki mayoritas Raft untuk melanjutkan penulisan.

Perlu dicatat bahwa ketiga "zona" di sini hanyalah label pada satu host. Secara logika penempatan replika sudah benar, tetapi secara fisik kegagalan host tetap mematikan semuanya. Pada penerapan nyata, label zona harus benar-benar berbeda secara fisik.

### 6.4 Adaptasi dari Linux ke macOS

Tiga hal di modul tidak bisa diterapkan apa adanya di macOS, dan penggantinya perlu dijelaskan agar tidak dianggap langkah yang terlewat:

1. `post_install.sh` tidak ada pada paket macOS, dan pada praktikum ini tidak diperlukan karena container sudah menyiapkan direktori dan berkas konfigurasi.
2. `/etc/security/limits.conf` tidak ada di macOS. Batas `nofile` diterapkan lewat `ulimits` pada Compose dan diverifikasi dengan `ulimit -n` di dalam container (1 048 576).
3. Banyak alamat loopback (`127.0.0.2`, `127.0.0.3`) di macOS memerlukan alias `lo0` manual. Dengan container, tiap node sudah punya IP sendiri (`172.18.0.2`, `.3`, `.4`), sehingga tidak perlu konfigurasi tambahan.

Konsekuensinya, langkah "ekstrak tarball ke `~/software/dbms/yugabytedb` lalu buat symlink" juga tidak dipakai. Sebagai gantinya, versi yang dipakai dipatok pada image `yugabytedb/yugabyte:2025.2.9.1-b3`, yang justru lebih reprodusibel karena versinya tidak bisa tertukar.

### 6.5 Efek samping batas memori

Karena Docker Desktop dibatasi 7,75 GiB, tiap node diberi batas 512 MB untuk master dan 1 GiB untuk tserver. Nilai ini cukup untuk praktikum, tetapi tidak mewakili konfigurasi produksi. Pada klaster sungguhan, batas memori ditentukan dari volume data, jumlah koneksi, dan ukuran _block cache_. Menurunkan batas terlalu jauh akan memaksa pembacaan dari disk dan membuat hasil uji performa menyesatkan, sehingga angka waktu pada laporan ini hanya sah untuk beban 12 baris.

---

## 7. Kendala dan Solusi

| Kendala                                                                                                                                                  | Solusi                                                                                                                                                                |
| -------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `docker compose up` gagal: `bind: address already in use` pada port 7000                                                                                 | Port 7000 di macOS dipakai AirPlay Receiver (`ControlCenter`). Mapping `7000:7000` dihapus dari Compose; UI tetap diakses lewat port 15433                            |
| `yb_servers()` hanya menampilkan `127.0.0.1` dan node2/node3 gagal join dengan pesan `Node at the join ip provided is not reachable`                     | `--advertise_address` tidak diset sehingga YugabyteDB hanya mendengarkan loopback. Ditambahkan `--advertise_address=$(hostname -I \| cut -d' ' -f1)` pada ketiga node |
| `--listen and --advertise_address flags are same. --listen is depricated`                                                                                | Flag `--listen` dibuang; cukup memakai `--advertise_address`                                                                                                          |
| node1 berstatus tidak sehat padahal prosesnya jalan, dan `ysqlsh -h 127.0.0.1` ditolak                                                                   | Setelah advertise memakai IP container, YSQL hanya mendengarkan IP tersebut. Healthcheck diubah memakai IP container, dan koneksi memakai `bin/ysqlsh -h node1`       |
| `yugabyted is not running` padahal klaster hidup                                                                                                         | CLI memakai `base_dir` default `/root/var`. Semua perintah `yugabyted` diberi `--base_dir=/home/yugabyte/var`                                                         |
| Data tidak masuk volume setelah container dibuat ulang                                                                                                   | `--base_dir` belum diset sehingga data ditulis ke `/root/var`. Ditambahkan `--base_dir=/home/yugabyte/var` sesuai titik pasang volume                                 |
| node2 keluar dengan `Exited (137)` berulang                                                                                                              | Percobaan pertama karena kehabisan memori Docker VM, lalu ditambahkan `--master_flags`/`--tserver_flags` untuk membatasi memori per node                              |
| node2 tetap `Exited (137)` dengan log `Unable to change master config: Leader is not ready for Config Change, there is already one server in transition` | node2 dan node3 join bersamaan sehingga rebutan perubahan konfigurasi Raft. Urutan dibuat serial: node2 punya healthcheck, node3 `depends_on node2: service_healthy`  |
| `ysqlsh` dari macOS tidak bisa konek ke `localhost:5433`                                                                                                 | `ysqlsh` dijalankan di dalam container dengan `-h node1`, atau memakai port terbitan `5433` dari host                                                                 |

---

## 8. Kesimpulan

1. Data terdistribusi pada YugabyteDB dibangun dari dua lapis: pemotongan tabel menjadi tablet dan replikasi tiap tablet mengikuti konsensus Raft. Keduanya bekerja bersama, sehingga sistem tetap melayani permintaan ketika satu node atau satu zona hilang.
2. Klaster tiga node dengan RF 3 dan `--fault_tolerance=zone` berhasil dijalankan, dengan tiga zona berbeda dan _leader_ tablet yang tersebar merata di ketiga node.
3. `SPLIT AT VALUES ((3),(6),(9))` menghasilkan empat tablet dengan batas yang deterministik, dibuktikan lewat `yb-admin list_tablets` maupun `yb_servers()`.
4. Range sharding memungkinkan _partition pruning_. Query satu baris hanya menyentuh 1 tablet (1 Read Ops, 1 baris), dan query rentang yang melewati batas tablet hanya menyentuh 2 tablet (2 Read Ops, 3 baris) dari total 4 tablet.
5. Hash sharding tidak dapat melakukan _pruning_ untuk query rentang. Query `id > 2 AND id < 6` pada tabel hash membaca seluruh 12 baris lalu menyaringnya, meskipun hasil akhirnya hanya 3 baris.
6. Pemilihan strategi _sharding_ harus mengikuti pola akses: range untuk pembacaan per rentang, hash untuk distribusi tulis yang merata. Kesalahan memilih strategi tidak terlihat pada data kecil, tetapi menjadi beban besar ketika volume data bertambah.
7. Lingkungan macOS dapat dipakai untuk praktikum ini melalui container Linux, dengan catatan tiga penyesuaian: penggantian `limits.conf` lewat `ulimits`, penggantian alamat loopback lewat IP container, dan pembatasan memori karena Docker Desktop memiliki RAM terbatas.
8. Sertifikasi **Administrator: Fundamentals Exam** dari Yugabyte University berhasil diperoleh sebagai bukti pemahaman konsep dasar YugabyteDB, dan kredensialnya dapat diverifikasi publik.

---

## 9. Referensi

1. Modul 10 — _Data Terdistribusi_, Praktikum Sistem Terdistribusi dan Terdesentralisasi, Prodi Informatika, Universitas Teknologi Digital Indonesia. Penulis: Dr. Bambang Purnomosidi D. P.
2. YugabyteDB Docs — _YugabyteDB releases v2025.2 (LTS)_ — <https://docs.yugabyte.com/stable/releases/ybdb-releases/v2025.2/>
3. YugabyteDB Docs — _Quick start for macOS_ — <https://docs.yugabyte.com/stable/quick-start/macos/>
4. YugabyteDB Docs — _Data distribution and sharding_ — <https://docs.yugabyte.com/stable/explore/going-beyond-sql/data-distribution/>
5. YugabyteDB Docs — _yugabyted reference_ — <https://docs.yugabyte.com/stable/reference/configuration/yugabyted/>
6. YugabyteDB Docs — _Fault tolerance and replica placement_ — <https://docs.yugabyte.com/stable/architecture/docdb-replication/replication/>
7. Docker Docs — _Compose file reference, depends_on and healthcheck_ — <https://docs.docker.com/compose/compose-file/>
8. Yugabyte University — <https://university.yugabyte.com/>
9. Kredensial Administrator: Fundamentals Exam — <https://certificates.yugabyte.com/5632e9bc-4650-4f2b-8ef4-af9eaec7854f>
