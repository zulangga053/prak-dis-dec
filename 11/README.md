# Laporan Praktikum Sistem Terdistribusi dan Terdesentralisasi

## Pertemuan 11 — Sistem Terdesentralisasi, Blockchain dan Web 3.0

### Identitas

- Nama: **Zul Ikhwanul Anggara**
- NIM: **255410043**
- Kelas: **Informatika-1**
- Tanggal Praktikum: **10 Desember 2026**

---

## 1. Tujuan

1. Membedakan sistem terdesentralisasi, blockchain, dan Web 3.0, karena ketiganya sering dianggap satu hal padahal berada pada level yang berbeda.
2. Menguji sifat fungsi hash SHA-256 (deterministik, panjang tetap, satu arah, dan _avalanche effect_) melalui kode Python.
3. Membangun blockchain sederhana bernama `UtdiBlockchain` dan menjelaskan peran setiap atribut blok: `idx`, `timestamp`, `data`, `previous_hash`, `nonce`, dan `hash`.
4. Membuktikan bahwa rantai blok bersifat _tamper-evident_: mengubah satu bagian data membuat rantai tidak lagi valid.
5. Membuat akun Ethereum dengan MetaMask, mengaktifkan jaringan uji Sepolia, dan mengisi wallet dengan token testnet dari faucet sebagai persiapan praktikum _smart contract_.

---

## 2. Dasar Teori

### 2.1 Tiga level: arsitektur, teknologi, visi

Materi modul ini menyusun tiga konsep yang saling berkaitan tetapi tidak sama:

- **Sistem terdesentralisasi** adalah arsitektur. Kontrol dan pengambilan keputusan didelegasikan ke sekumpulan node yang saling terhubung, bukan ke satu otoritas pusat.
- **Blockchain** adalah salah satu teknologi untuk mewujudkan arsitektur tersebut. Sistem terdesentralisasi tidak identik dengan blockchain, karena ada alternatif lain seperti jaringan P2P biasa atau Holochain.
- **Web 3.0** adalah visi internet generasi ketiga yang menekankan desentralisasi, transparansi, dan kontrol penuh pengguna atas data pribadinya, berbeda dari Web 2.0 yang dikuasai perusahaan platform besar.

Pemisahan ini penting supaya tidak salah menyimpulkan: memakai blockchain belum tentu berarti aplikasinya sudah terdesentralisasi, dan sebaliknya.

### 2.2 Fungsi hash pada blockchain

Hash adalah string angka dan karakter hasil suatu algoritma terhadap sebuah masukan. Pada modul digunakan SHA-256, yang selalu menghasilkan 64 digit heksadesimal. Empat sifatnya yang relevan:

| Sifat         | Penjelasan                                             | Kepentingan pada blockchain                            |
| ------------- | ------------------------------------------------------ | ------------------------------------------------------ |
| Deterministik | Masukan sama → hash sama, di mesin mana pun            | Semua node dapat memverifikasi blok yang sama          |
| Panjang tetap | Keluaran selalu 256 bit, berapa pun panjang masukannya | Blok berukuran apa pun punya sidik jari berukuran sama |
| Satu arah     | Dari hash sulit memperoleh kembali masukannya          | Isi blok tidak bisa dibongkar dari hash-nya            |
| _Avalanche_   | Perubahan 1 bit masukan mengubah banyak bit keluaran   | Perubahan data sekecil apa pun langsung terlihat       |

### 2.3 Struktur blok dan rantai

Blok pada praktikum ini menyimpan lima atribut. Semuanya digabung menjadi satu string lalu di-hash menjadi `hash` blok:

- `idx` — nomor urut blok pada rantai.
- `timestamp` — waktu pembuatan blok dari `time.time()`.
- `data` — muatan blok, pada praktikum berupa teks transfer koin.
- `previous_hash` — hash blok sebelumnya, inilah pengunci antar blok.
- `nonce` — "number used only once", pada blockchain nyata diubah berulang sampai hash memenuhi target kesulitan (_proof of work_).

Blok pertama disebut **blok genesis**. Karena tidak punya pendahulu, `previous_hash`-nya diisi `"0"`. Setiap blok baru mengambil `hash` blok terakhir sebagai `previous_hash`-nya, sehingga terbentuk rantai yang saling mengunci. Kalau satu blok diubah, hash-nya berubah, dan semua blok sesudahnya menjadi tidak cocok.

### 2.4 Tipe blockchain dan Ethereum

Berdasarkan siapa yang boleh bergabung, blockchain dibagi menjadi **public**, **private**, dan **consortium**. Ethereum yang dipakai pada praktikum ini termasuk public blockchain, karena siapa pun bisa menjadi node dan bertransaksi. Ethereum juga punya implementasi private, yaitu Hyperledger Besu untuk private network.

Untuk memakai Ethereum perlu akun, dan akun dibuat lewat wallet. Wallet yang dipakai adalah MetaMask. Wallet tidak menyimpan koin, melainkan kunci privat; saldo dan riwayat transaksi berada di blockchain dan dihitung dari state jaringan. Recovery phrase adalah bentuk lain dari kunci privat tersebut, sehingga siapa pun yang memegangnya memegang akun secara penuh.

Karena transaksi di mainnet memerlukan ETH bernilai nyata, praktikum memakai testnet **Sepolia**. Mekanisme transaksi dan gas-nya sama dengan mainnet, hanya nilai ETH-nya nol. ETH testnet diperoleh dari **faucet**, yang biasanya membatasi jumlah dan frekuensi permintaan per alamat.

---

## 3. Alat dan Bahan

- MacBook Pro Apple Silicon, macOS 15.x
- Python 3.13.18 — hanya modul standar `hashlib` dan `time`
- Terminal (zsh) dan editor kode
- Google Chrome + ekstensi **MetaMask** (modul memakai Firefox; saya memakai Chrome karena ekstensi sudah terpasang di peramban ini, mekanismenya sama)
- Jaringan uji **Ethereum Sepolia**
- Faucet <https://faucets.chain.link/>
- Berkas praktikum pada `11/src/`:
  - `hash_demo.py`
  - `CoreBlockchain.py`
  - `UtdiBlockchain.py`
  - `blockchain_demo_01.py`
  - `blockchain_tamper_demo.py` (tambahan, untuk membuktikan sifat _tamper-evident_)

---

## 4. Langkah Pengerjaan

### 4.1 Membuat hash dari sebuah string (Tugas 1)

Langkah pertama adalah melihat bagaimana sebuah teks berubah menjadi hash. Berkas `11/src/hash_demo.py`:

```python
import hashlib

text = "UTDI"
text_object = hashlib.sha256(text.encode("utf-8"))
hex_dig = text_object.hexdigest()
print(f"SHA256 hash : {hex_dig}")

text = "Fakultas Teknologi Informasi"
hash_object = hashlib.sha256(text.encode("utf-8"))
hex_dig = hash_object.hexdigest()
print(f"SHA256 hash : {hex_dig}")

# Bukti avalanche: satu karakter berubah, seluruh hash berubah.
for t in ("UTDI", "UTD1"):
    print(f"{t!r:8} -> {hashlib.sha256(t.encode()).hexdigest()}")
```

Dijalankan dari dalam direktori `11/src`:

```bash
python3 hash_demo.py
```

Hasilnya:

```text
SHA256 hash : e26d7d497c24e33ca2027102df133770c250847dd64280218fb7cb38a5127e64
SHA256 hash : 55763386b23c14645c89874760dd19a42023e7b67b080e4d0d142ac82ef608fa
'UTDI'   -> e26d7d497c24e33ca2027102df133770c250847dd64280218fb7cb38a5127e64
'UTD1'   -> e84d094a98ef9c137d9a7f7b18824c3d7f764713a8119d3f72737f751b6dd83a
```

![Hasil eksekusi hash_demo.py](images/01-hash-demo.png)

Nilai hash `UTDI` di sini persis sama dengan yang tampil pada modul, yaitu `e26d7d49…7e64`. Itu bukti bahwa fungsi hash tidak bergantung pada mesin, waktu, maupun sesi Python.

### 4.2 Membuat kelas blok (`CoreBlockchain.py`)

Berkas `11/src/CoreBlockchain.py` berisi satu kelas yang mewakili satu blok:

```python
import hashlib
import time

class CoreBlockchain:
    def __init__(self, idx, data, previous_hash):
        self.idx = idx
        self.timestamp = time.time()
        self.data = data
        self.previous_hash = previous_hash
        self.nonce = 0
        self.hash = self.count_hash()

    def count_hash(self):
        block_contents = (
            str(self.idx) +
            str(self.timestamp) +
            str(self.data) +
            str(self.previous_hash) +
            str(self.nonce)
        )
        return hashlib.sha256(block_contents.encode()).hexdigest()
```

Perhatikan bahwa hash dihitung sekali di akhir `__init__`, setelah semua atribut terisi. Isi blok digabung dengan konkatenasi string, lalu di-encode ke bytes sebelum masuk ke SHA-256.

### 4.3 Membuat rantai blok (`UtdiBlockchain.py`)

Berkas `11/src/UtdiBlockchain.py` mengelola daftar blok:

```python
import CoreBlockchain

class UtdiBlockchain:
    def __init__(self):
        self.chain = []
        self.init_genesis_block()

    def init_genesis_block(self):
        first_block = CoreBlockchain.CoreBlockchain(0, "Blok Genesis / Awal", "0")
        self.chain.append(first_block)

    def add_block(self, new_data):
        last_block = self.chain[-1]
        new_block = CoreBlockchain.CoreBlockchain(
            idx=len(self.chain),
            data=new_data,
            previous_hash=last_block.hash
        )
        self.chain.append(new_block)
```

Saat objek dibuat, rantai langsung berisi satu blok genesis. Setiap pemanggilan `add_block` mengambil blok terakhir, memakai `hash`-nya sebagai `previous_hash` blok baru, lalu menambahkan blok baru ke ujung rantai.

### 4.4 Menjalankan demo blockchain (Tugas 2)

Berkas `11/src/blockchain_demo_01.py` membuat satu rantai berisi genesis dan dua blok transaksi:

```python
import UtdiBlockchain

informatika_blockchain = UtdiBlockchain.UtdiBlockchain()

# Membuat 2 data:
informatika_blockchain.add_block("Bambang transfer ke Zaky sebesar 5 koin")
informatika_blockchain.add_block("Zaky transfer ke Didik sebesar 10 koin")

# Cetak isi Blockchain
for block in informatika_blockchain.chain:
    print(f"Blok #{block.idx}")
    print(f"Data: {block.data}")
    print(f"Hash Sebelumnya: {block.previous_hash}")
    print(f"Hash Sekarang  : {block.hash}\n" + "-"*40)
```

```bash
python3 blockchain_demo_01.py
```

Hasilnya:

```text
Blok #0
Data: Blok Genesis / Awal
Hash Sebelumnya: 0
Hash Sekarang  : d2f66d715b6939f53316139b25f1fc6dcd3420aa103e4dfe83e7108ef036e60
----------------------------------------
Blok #1
Data: Bambang transfer ke Zaky sebesar 5 koin
Hash Sebelumnya: d2f66d715b6939f53316139b25f1fc6dcd3420aa103e4dfe83e7108ef036e60
Hash Sekarang  : b2494e0bcb32b855b4e4c11de526c2eac938190e3c0da5c1543e64c8ad7505ebd4
----------------------------------------
Blok #2
Data: Zaky transfer ke Didik sebesar 10 koin
Hash Sebelumnya: b2494e0bcb32b855b4e4c11de526c2eac938190e3c0da5c1543e64c8ad7505ebd4
Hash Sekarang  : b330669608f0b6e7e40874800a4aebc23f012d6859fba8e323cd734fa7abe71a5
----------------------------------------
```

![Isi kode dan hasil eksekusi blockchain_demo_01.py](images/02-blockchain-demo.png)

### 4.5 Menguji sifat tamper-evident

Modul tidak meminta langkah ini, tetapi tanpa pengujian, klaim "blockchain tidak bisa diubah" hanya menjadi hafalan. Saya menambahkan `11/src/blockchain_tamper_demo.py` yang mengubah data blok #1 setelah rantai terbentuk, lalu memeriksa ulang keterkaitan antar blok:

```python
import UtdiBlockchain

def is_chain_valid(chain):
    for i in range(1, len(chain)):
        if chain[i].previous_hash != chain[i - 1].count_hash():
            return False
    return True

bc = UtdiBlockchain.UtdiBlockchain()
bc.add_block("Bambang transfer ke Zaky sebesar 5 koin")
bc.add_block("Zaky transfer ke Didik sebesar 10 koin")

print("valid sebelum diubah :", is_chain_valid(bc.chain))

bc.chain[1].data = "Bambang transfer ke Zaky sebesar 5000 koin"
print("valid setelah diubah :", is_chain_valid(bc.chain))
print("hash blok 1 lama     :", bc.chain[1].hash)
print("hash blok 1 sekarang :", bc.chain[1].count_hash())
```

```bash
python3 blockchain_tamper_demo.py
```

Hasilnya:

```text
valid sebelum diubah : True
valid setelah diubah : False
hash blok 1 lama     : e3312bda94906836c1d87a4962843d398aa5cd62308ac671fcad2172e4051a
hash blok 1 sekarang : cb6b4709129d45f63c50c149055931ceed838372ccd8823ce0f2f4016a469376
```

![Hasil eksekusi blockchain_tamper_demo.py](images/03-tamper-demo.png)

### 4.6 Memasang MetaMask

Ekstensi MetaMask dipasang dari Chrome Web Store (halaman `chromewebstore.google.com/detail/metamask/...`) dan dipasang oleh Consensys Software Inc. Setelah terpasang, ekstensi dipin pada toolbar agar mudah dibuka saat transaksi.

![Halaman ekstensi MetaMask di Chrome Web Store](images/04-metamask-install.png)

### 4.7 Membuat akun dan menamainya

Wallet dibuat dengan opsi **Create a new wallet**, password wallet diisi, lalu recovery phrase disimpan di tempat aman dan tidak pernah dimasukkan ke repositori maupun tangkapan layar. Akun kemudian diganti namanya menjadi **Wallet George** lewat menu akun.

Alamat akun yang dipakai:

```text
0x5EaBd98Ac49eA5EAE701af0BFad8A352A87Bd99f
```

![Daftar akun pada MetaMask](images/05-metamask-akun.png)

### 4.8 Mengaktifkan jaringan uji Sepolia

Menu **Networks** dibuka, opsi **Show test networks** diaktifkan, lalu **Sepolia** dipilih. Setelah aktif, MetaMask menampilkan saldo dalam satuan SepoliaETH, bukan ETH.

![Jaringan Sepolia aktif pada MetaMask](images/06-metamask-sepolia.png)

### 4.9 Meminta token testnet dari faucet

Faucet Chainlink dibuka pada <https://faucets.chain.link/>, lalu kartu **Ethereum Sepolia** yang berbunyi "Drips 0.5 ETH" dipilih dan dilanjutkan dengan **Continue**. Alamat wallet dimasukkan, koneksi ke MetaMask disetujui, dan **Signature Request** dikonfirmasi.

![Pemilihan faucet Ethereum Sepolia](images/08-faucet-chainlink.png)

Permintaan kemudian selesai dengan status **Success**. Transaksi faucet tercatat dengan hash `0x562e…aeca`.

![Permintaan token selesai dengan status Success](images/07-faucet-chainlink-get-tokens.png)

### 4.10 Memeriksa hasil di block explorer

Alamat wallet diperiksa di <https://sepolia.etherscan.io/address/0x5EaBd98Ac49eA5EAE701af0BFad8A352A87Bd99f>. Hasilnya: **ETH BALANCE 0 ETH**, **TOKEN HOLDINGS $0.00 (1 Tokens)**, dan pada tab token terdapat **1 Token Transfer** dengan jumlah **25 LINK**, sedangkan daftar transaksi biasa kosong.

![Alamat wallet pada Sepolia Etherscan](images/09-metamask-saldo-sepolia.png)

---

## 5. Hasil Praktikum

### 5.1 Hasil kode

| Berkas                      | Hasil                                                                                                         |
| --------------------------- | ------------------------------------------------------------------------------------------------------------- |
| `hash_demo.py`              | Hash `UTDI` = `e26d7d49…7e64` (identik dengan modul), hash FTI `55763386…08fa`, hash `UTD1` = `e84d094a…d83a` |
| `CoreBlockchain.py`         | Kelas blok dengan hash SHA-256 atas gabungan `idx + timestamp + data + previous_hash + nonce`                 |
| `UtdiBlockchain.py`         | Rantai berisi genesis, lalu dua blok transaksi yang saling terkunci lewat `previous_hash`                     |
| `blockchain_demo_01.py`     | Tiga blok tercetak; `hash` blok #0 menjadi `previous_hash` blok #1, dan seterusnya                            |
| `blockchain_tamper_demo.py` | Verifikasi rantai berubah dari `True` menjadi `False` setelah data blok #1 diubah                             |

### 5.2 Hasil pembuatan akun Ethereum

| Item              | Nilai                                                   |
| ----------------- | ------------------------------------------------------- |
| Wallet            | MetaMask (Chrome), nama akun **Wallet George**          |
| Alamat            | `0x5EaBd98Ac49eA5EAE701af0BFad8A352A87Bd99f`            |
| Jaringan          | Ethereum Sepolia                                        |
| Permintaan faucet | Status **Success**, hash transaksi `0x562e…aeca`        |
| Saldo ETH Sepolia | **0 ETH**                                               |
| Token yang masuk  | **25 LINK** (ERC-20), tercatat sebagai 1 token transfer |
| Transaksi keluar  | Belum ada                                               |

### 5.3 Jawaban Tugas 3

**a. DApps (Decentralized Applications).** Aplikasi yang logika dan penyimpanan datanya berjalan di blockchain lewat _smart contract_, sehingga tidak bergantung pada satu server milik satu perusahaan. Antarmuka pengguna tetap berupa web atau mobile biasa, tetapi bagian "backend"-nya adalah kontrak yang dieksekusi oleh banyak node dan setiap aksi pengguna ditandatangani lewat wallet. Konsekuensinya, DApp tidak bisa diam-diam mengubah aturan atau menghapus data pengguna, tetapi juga tidak bisa diperbaiki secepat aplikasi terpusat: kesalahan pada kontrak yang sudah terpasang sulit ditarik kembali.

**b. NFT (Non-Fungible Token).** Token pada blockchain yang unik dan tidak bisa ditukar satu-satu dengan token lain, berbeda dari ETH atau token ERC-20 yang setiap unitnya identik. NFT dipakai sebagai catatan kepemilikan atas aset digital: karya seni, item permainan, tiket, hingga sertifikat. Yang tersimpan di blockchain umumnya adalah kepemilikan dan metadata berupa URI menuju berkas di penyimpanan terdesentralisasi seperti IPFS, bukan berkas gambarnya sendiri. Jadi NFT membuktikan siapa pemilik sah sebuah catatan, bukan menjamin bahwa berkasnya asli.

**c. DEX (Decentralized Exchange).** Bursa tukar token yang berjalan sebagai smart contract tanpa perantara yang memegang dana pengguna. Model yang paling umum adalah _automated market maker_ dengan _liquidity pool_, di mana harga mengikuti rasio cadangan token di dalam pool (misalnya rumus `x * y = k`), bukan order book. Pengguna tetap memegang kunci privatnya sendiri. Risikonya pun berbeda dari bursa terpusat: bukan risiko bursa bangkrut atau membekukan akun, melainkan _impermanent loss_, _slippage_, dan kemungkinan kontrak yang cacat.

**d. Tokenization.** Proses mengubah hak atas suatu aset menjadi token yang bisa dipindahkan di blockchain. Contohnya properti yang dipecah menjadi seribu token, saham perusahaan privat, obligasi, atau kredit karbon. Manfaat utamanya adalah likuiditas (aset mahal bisa dibeli sebagian), penyelesaian transaksi yang cepat, dan catatan kepemilikan yang transparan. Persoalan terbesarnya bukan teknis tetapi legal: token harus diakui hukum sebagai bukti kepemilikan aset nyata, dan pengakuan itu bergantung pada yurisdiksi serta kustodian asetnya.

**e. Stablecoins.** Token yang nilainya dipatok pada aset lain, umumnya dolar AS, sehingga bisa dipakai sebagai alat tukar dan satuan hitung tanpa terkena volatilitas kripto. Tiga model utamanya:

| Model                   | Cara menjaga nilai                                              | Contoh     | Risiko utama                                            |
| ----------------------- | --------------------------------------------------------------- | ---------- | ------------------------------------------------------- |
| _Fiat-collateralized_   | Dijamin 1:1 oleh dolar tunai atau deposito di bank kustodian    | USDC, USDT | Risiko kustodian dan transparansi cadangan              |
| _Crypto-collateralized_ | Dijamin kripto dengan rasio di atas 100% dan likuidasi otomatis | DAI        | Volatilitas agunan ketika pasar jatuh tajam             |
| _Algorithmic_           | Jumlah token diatur algoritma tanpa agunan penuh                | UST (2022) | Kehilangan kepercayaan → _death spiral_, terbukti gagal |

**2. Peranti pengembangan untuk membangun DApp di Ethereum.** Pilihan saya adalah **Foundry**, dengan perbandingan berikut.

| Kebutuhan                     | Foundry                 | Hardhat                   | Remix IDE                   |
| ----------------------------- | ----------------------- | ------------------------- | --------------------------- |
| Bahasa pengujian              | Solidity (`forge test`) | JavaScript/TypeScript     | Tidak ada, uji manual di UI |
| Kecepatan kompilasi dan uji   | Sangat cepat (Rust)     | Sedang (Node.js)          | Cepat untuk berkas kecil    |
| Rantai lokal                  | `anvil`                 | `hardhat node`            | Jaringan bawaan peramban    |
| Deploy dan verifikasi kontrak | `forge create`, `cast`  | Plugin dan task           | Klik tombol, fitur terbatas |
| Ketergantungan                | Sedikit, satu binary    | `node_modules` besar      | Tidak ada proyek di disk    |
| Reproduksibilitas konfigurasi | `foundry.toml`          | `package.json` + lockfile | Tidak ada berkas proyek     |

Alasannya: pengujian ditulis dalam Solidity, bahasa yang sama dengan kontraknya, sehingga tidak perlu berpindah konteks dan tidak memelihara dua _toolchain_ sekaligus. `forge` menjalankan ratusan uji dalam hitungan detik, `anvil` menyediakan rantai lokal sekali perintah, dan `cast` cukup untuk memeriksa state, memanggil kontrak, serta mengirim transaksi ke Sepolia dengan `--rpc-url` dan `--account`. Semua konfigurasi berada pada satu berkas teks, sehingga hasil build reprodusibel dan mudah dicatat pada laporan.

Kelemahan yang harus diterima: ekosistem plugin JavaScript lebih kaya di Hardhat, terutama untuk integrasi frontend dan otomasi deploy yang rumit. Untuk DApp yang sudah menyentuh React, saya akan tetap memakai Foundry untuk kontrak dan menambahkan **viem** atau **ethers** di sisi off-chain. **Remix** tetap berguna untuk eksperimen cepat dan latihan awal, tetapi tidak saya pakai sebagai peranti proyek karena tidak menghasilkan struktur repositori, uji otomatis, maupun riwayat versi.

---

## 6. Analisis

### 6.1 Tiga sifat hash yang terlihat dari satu skrip

Dari keluaran `hash_demo.py` ada tiga hal yang bisa dibuktikan sekaligus. Pertama, **deterministik**: hash `UTDI` di mesin saya sama persis dengan hash pada modul, `e26d7d49…7e64`. Fungsi hash tidak menyimpan state, tidak bergantung waktu, dan tidak bergantung arsitektur mesin. Kedua, **panjang tetap**: `UTDI` (4 karakter) dan `Fakultas Teknologi Informasi` (28 karakter) sama-sama menghasilkan 64 digit heksadesimal. Ketiga, **avalanche**: mengubah satu karakter terakhir dari `UTDI` menjadi `UTD1` mengubah hash secara menyeluruh, dari `e26d7d49…` menjadi `e84d094a…`, tanpa kemiripan yang bisa dimanfaatkan untuk menebak arah perubahan.

Sifat ketiga inilah yang membuat hash layak dipakai sebagai pengunci antar blok. Kalau isi blok berubah satu karakter saja, hash-nya berubah total, dan karena hash itu tercatat pada blok berikutnya, rantai langsung terlihat patah.

### 6.2 Membaca keterkaitan antar blok

Pada keluaran `blockchain_demo_01.py`, pola yang muncul konsisten:

- Blok #0 (genesis) punya `previous_hash = 0` karena tidak ada pendahulu.
- `hash` blok #0 (`d2f66d71…`) muncul kembali sebagai `previous_hash` blok #1.
- `hash` blok #1 (`b2494e0b…`) muncul kembali sebagai `previous_hash` blok #2.

Jadi setiap blok membawa identitas blok sebelumnya. Kalau data blok #1 diubah, hash blok #1 berubah, sehingga `previous_hash` blok #2 tidak lagi cocok. Untuk memulihkan konsistensi, seluruh blok sesudahnya harus dihitung ulang; dan pada blockchain nyata, penyerang juga harus menyalip perhitungan mayoritas node lain. Di titik itu biaya serangan menjadi lebih besar daripada keuntungannya.

### 6.3 Bukti kuantitatif sifat tamper-evident

Pengujian pada bagian 4.5 memberi angka yang jelas. Sebelum data diubah, `is_chain_valid` mengembalikan `True`. Setelah `data` blok #1 diganti dari `5 koin` menjadi `5000 koin`, hasilnya `False`. Hash blok #1 yang dihitung ulang (`cb6b4709…`) berbeda dari hash yang tercatat saat blok dibuat (`e3312bda…`). Yang berubah hanya satu atribut pada satu blok, tetapi efeknya menjalar ke seluruh rantai sesudahnya — inilah inti jaminan integritas blockchain.

Perlu dicatat, verifikasi ini bekerja karena `count_hash()` dihitung ulang dari atribut blok saat ini. Kalau yang diubah adalah hash yang tersimpan, bukan datanya, maka pemeriksaan seperti ini tidak cukup; pada implementasi nyata, hash divalidasi ulang oleh setiap node dan blok yang tidak valid ditolak.

### 6.4 Bagian yang belum ada pada `UtdiBlockchain`

Supaya tidak menimbulkan kesan bahwa ini sudah blockchain lengkap, beberapa hal perlu disebut terang-terangan:

1. **`nonce` tidak pernah dipakai.** Nilainya selalu `0` dan tidak pernah diiterasi. Pada blockchain sesungguhnya, `nonce` diubah-ubah di dalam _mining loop_ sampai hash memenuhi target kesulitan. Di sini hash hanya dihitung sekali di `__init__`, sehingga tidak ada _proof of work_ dan tidak ada biaya komputasi untuk menambah blok.
2. **Tidak ada fungsi verifikasi di dalam kelas.** `is_chain_valid` saya tulis terpisah pada skrip demo, sehingga rantai tetap bisa dibangun tanpa pernah diperiksa.
3. **Tidak ada jaringan dan konsensus.** Rantai hidup di memori satu proses: tidak ada node lain, tidak ada replikasi, tidak ada kesepakatan. Padahal tiga hal itulah yang membuat sebuah sistem disebut terdesentralisasi. Yang dibuktikan praktikum ini adalah **struktur data dan sifat kriptografisnya**, bukan desentralisasinya.
4. **`timestamp` memakai `time.time()`.** Nilainya berbeda setiap kali dijalankan, sehingga hash blok juga berbeda. Ini bukan kesalahan, tetapi konsekuensinya nilai hash pada laporan ini hanya berlaku untuk satu kali eksekusi; yang bisa dibandingkan antar-run adalah pola `hash` → `previous_hash`, bukan angka hash tunggal.
5. **Tidak ada tanda tangan digital.** Pada blockchain nyata, blok berisi transaksi yang sudah ditandatangani pemilik kunci privat, sehingga node bisa memverifikasi keabsahan pengirim tanpa perlu tahu identitasnya.

Koreksi kecil terhadap modul: komentar pada `init_genesis_block` menulis _"Genesis always has 9 for previous block"_. Itu salah ketik, karena kode di bawahnya memakai `"0"` dan `"0"` memang nilai yang benar untuk blok tanpa pendahulu.

### 6.5 Mengapa praktikum berhenti di wallet, bukan di transaksi

Permintaan faucet berstatus **Success**, tetapi yang masuk ke wallet adalah **25 LINK**, bukan ETH Sepolia. Di Sepolia Etherscan saldo ETH tetap `0 ETH`, sementara token LINK tercatat sebagai satu token transfer. Akibatnya wallet ini belum bisa dipakai untuk mengirim transaksi atau men-_deploy_ kontrak, karena biaya gas dibayar dalam ETH, bukan LINK.

Dari sisi konsep, ini justru memperlihatkan pemisahan yang penting: **ETH adalah aset native jaringan** yang dipakai untuk gas, sedangkan **token ERC-20 seperti LINK adalah kontrak di atas jaringan itu** dan tidak bisa dipakai membayar gas. Saldo token yang terlihat pada wallet berasal dari pembacaan kontrak token, bukan dari saldo akun. Faucet Chainlink juga membatasi drip per alamat dan per jaringan, sehingga drip ETH bisa ditolak atau tidak terpenuhi walaupun permintaan tercatat sukses.

Karena itu, langkah lanjutan yang saya rencanakan sebelum masuk ke praktikum smart contract adalah meminta ETH Sepolia dari faucet alternatif, misalnya faucet Sepolia milik Alchemy atau Google Cloud Web3, lalu memverifikasi bahwa saldo ETH pada alamat di atas sudah lebih dari nol. Tanpa itu, deploy kontrak pada pertemuan berikutnya tidak akan bisa dieksekusi.

### 6.6 Testnet sebagai lingkungan latihan yang jujur

Sepolia dipakai karena mekanismenya sama dengan mainnet: transaksi harus ditandatangani, tetap membayar gas, dan tidak bisa dibatalkan. Yang berbeda hanya nilai ekonominya. Konsekuensi yang perlu diingat: **kunci privat testnet tidak boleh dipakai ulang di mainnet**. Recovery phrase yang dibuat pada praktikum ini harus diperlakukan sebagai data sekali pakai dan disimpan terpisah dari aset nyata.

Selain itu, kejadian pada bagian 4.9 menunjukkan bahwa faucet adalah sumber daya terbatas dan tidak selalu memberikan aset yang kita pilih. Pada pengujian nyata, keterbatasan ini harus diperhitungkan sejak awal, misalnya dengan menyiapkan dua sumber faucet sebelum menjalankan rangkaian deploy.

---

## 7. Kendala dan Solusi

| Kendala                                                                          | Solusi                                                                                                                                         |
| -------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| Potongan kode hash pada modul hanya berupa tangkapan layar sesi REPL, bukan teks | Kode ditulis ulang menjadi `hash_demo.py`, lalu hasilnya dicocokkan dengan hash modul (`e26d7d49…7e64`) untuk memastikan implementasinya benar |
| Komentar modul menyebut blok genesis memakai `9` sebagai `previous_hash`         | Nilai yang benar adalah `"0"`; kode mengikuti `"0"` dan koreksi dicatat pada bagian 6.4                                                        |
| Nama berkas demo salah ketik menjadi `blockhain_demo_01.py`                      | Diubah menjadi `blockchain_demo_01.py` agar sesuai dengan nama pada modul                                                                      |
| Hash blok berbeda setiap kali demo dijalankan                                    | Bukan kegagalan: `timestamp` memakai `time.time()`. Pembahasan diarahkan pada pola `hash` → `previous_hash`, bukan pada nilai hash tunggal     |
| Modul memakai Firefox, sedangkan ekstensi MetaMask sudah terpasang di Chrome     | Praktikum dilakukan di Chrome; langkah dan hasilnya sama karena ekstensi dan jaringannya identik                                               |
| Akun baru masih bernama "Account 1"                                              | Diganti melalui menu akun menjadi **Wallet George** agar mudah dikenali saat memilih akun pada transaksi                                       |
| Drip 0.5 ETH Sepolia tidak masuk walaupun permintaan faucet berstatus Success    | Hanya drip 25 LINK yang berhasil; dicatat pada bagian 4.10 dan 6.5, dan direncanakan memakai faucet alternatif                                 |
| Saldo ETH pada alamat masih `0 ETH` di Sepolia Etherscan                         | Diverifikasi lewat block explorer, bukan hanya dari tampilan wallet, agar status saldo benar-benar terbaca                                     |

---

## 8. Kesimpulan

1. Sistem terdesentralisasi, blockchain, dan Web 3.0 berada pada tiga level berbeda: arsitektur, teknologi, dan visi. Blockchain hanyalah salah satu cara mewujudkan arsitektur terdesentralisasi, dan memakai blockchain belum otomatis menjadikan sebuah aplikasi Web 3.0.
2. Fungsi hash SHA-256 terbukti deterministik (hash `UTDI` identik dengan modul), menghasilkan keluaran berpanjang tetap 64 digit heksadesimal, dan memiliki _avalanche effect_ — perubahan satu karakter pada `UTDI` → `UTD1` mengubah hash secara menyeluruh.
3. `UtdiBlockchain` membentuk rantai dengan menyimpan `hash` blok sebelumnya ke dalam `previous_hash` blok berikutnya, dimulai dari blok genesis yang `previous_hash`-nya `"0"`.
4. Sifat _tamper-evident_ terbukti secara terukur: setelah data blok #1 diubah dari `5 koin` menjadi `5000 koin`, verifikasi rantai berubah dari `True` menjadi `False` meskipun hanya satu atribut yang disentuh.
5. Implementasi pada modul ini belum merupakan blockchain lengkap. `nonce` tidak pernah diiterasi sehingga tidak ada _proof of work_, tidak ada fungsi verifikasi bawaan, dan tidak ada jaringan maupun konsensus. Yang dibuktikan adalah struktur data dan keterkaitan kriptografisnya, bukan desentralisasi.
6. Wallet Ethereum menyimpan kunci privat, bukan koin; saldo dan riwayat transaksi berada di blockchain. Recovery phrase setara dengan kunci tersebut, sehingga perlakuan keamanannya sama dengan aset yang dilindunginya.
7. Praktikum berhasil membuat akun Ethereum pada jaringan uji Sepolia, tetapi permintaan faucet hanya menghasilkan 25 LINK dan bukan ETH. Karena gas dibayar dalam ETH, wallet ini belum siap untuk transaksi; diperlukan faucet alternatif sebelum praktikum smart contract.
8. Testnet memberi lingkungan latihan yang mekanismenya identik dengan mainnet tanpa nilai ekonomi, dengan catatan akun testnet harus dipisahkan dari akun mainnet.
9. Untuk membangun DApp di Ethereum, Foundry dipilih karena pengujian ditulis dalam Solidity, kompilasi dan uji berjalan cepat, konfigurasinya satu berkas, dan dependensinya sedikit; Hardhat tetap relevan untuk integrasi off-chain, sedangkan Remix hanya cocok untuk eksperimen cepat.

---

## 9. Referensi

1. Modul 11 — _Sistem Terdesentralisasi, Blockchain dan Web 3.0_, Praktikum Sistem Terdistribusi dan Terdesentralisasi, Prodi Informatika, Universitas Teknologi Digital Indonesia. Penulis: Dr. Bambang Purnomosidi D. P.
2. NIST FIPS 180-4 — _Secure Hash Standard (SHS)_ — <https://csrc.nist.gov/pubs/fips/180-4/upd1/final>
3. Python Documentation — `hashlib` — <https://docs.python.org/3/library/hashlib.html>
4. Ethereum.org — _Ethereum accounts_ — <https://ethereum.org/en/developers/docs/accounts/>
5. Ethereum.org — _Networks_ — <https://ethereum.org/en/developers/docs/networks/>
6. MetaMask Documentation — <https://docs.metamask.io/>
7. Chainlink Faucets — <https://faucets.chain.link/>
8. Sepolia Etherscan — <https://sepolia.etherscan.io/address/0x5EaBd98Ac49eA5EAE701af0BFad8A352A87Bd99f>
9. Foundry Book — <https://book.getfoundry.sh/>
10. Hyperledger Besu — _Private networks_ — <https://besu.hyperledger.org/private-networks>
