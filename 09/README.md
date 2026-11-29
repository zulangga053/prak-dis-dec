# Laporan Praktikum Sistem Terdistribusi dan Terdesentralisasi

## Pertemuan 09 — GraphQL dan gRPC untuk Arsitektur Microservices

### Identitas

- Nama: **Zul Ikhwanul Anggara**
- NIM: **255410043**
- Kelas: **Informatika-1**
- Tanggal praktikum: **26 November 2026**

---

## 1. Tujuan

1. Memahami peran GraphQL dan gRPC sebagai alternatif REST API pada arsitektur _microservices_.
2. Mampu membangun GraphQL server dengan Strawberry di atas basis data SQLite yang sudah ada, lalu mengaksesnya melalui GraphQL Explorer dan client `gql`.
3. Mampu mendefinisikan kontrak layanan melalui `service.proto`, mengompilasinya menjadi _stub_, serta membangun gRPC server dan client.
4. Mampu menerapkan GraphQL dan gRPC pada tabel `produk` dari tugas Modul 8 yang memiliki tipe data `INT`, `CHAR`, `VARCHAR`, `BOOLEAN`, dan `FLOAT`.

---

## 2. Dasar Teori

### 2.1 GraphQL

GraphQL adalah spesifikasi _query language_ untuk API di sisi server. Berbeda dengan REST yang menyediakan banyak _endpoint_ dengan bentuk respons tetap, GraphQL umumnya hanya memakai satu _endpoint_ dan membiarkan client menentukan sendiri field apa saja yang ingin diambil. Permintaan dikirim ke `/graphql`, lalu server mengembalikan JSON yang strukturnya mengikuti query tersebut.

Konsekuensinya, over-fetching dan under-fetching bisa ditekan: client cukup meminta `id` dan `nama` kalau hanya itu yang dibutuhkan. Namun, kebebasan di sisi client juga berarti server harus membatasi kompleksitas query agar tidak membebani basis data.

### 2.2 Strawberry

Strawberry adalah pustaka GraphQL untuk Python yang memakai _type hint_ dan decorator. Kelas biasa dapat dijadikan tipe GraphQL dengan `@strawberry.type`, sedangkan field pada `Query` dihubungkan ke sebuah _resolver_ melalui `strawberry.field(resolver=...)`. Strawberry juga menyediakan perintah `strawberry dev` untuk menjalankan _development server_ sekaligus GraphiQL, sehingga server tidak perlu dirakit manual dengan framework web terpisah.

### 2.3 gRPC dan Protocol Buffers

gRPC adalah mekanisme komunikasi antar dua node yang memakai _Protocol Buffers_ sebagai format serialisasi. Kontrak layanan ditulis di file `.proto`: pesan request, pesan response, dan `service` berisi kumpulan `rpc`. File tersebut dikompilasi dengan `grpc_tools.protoc` menjadi dua berkas Python, yaitu `service_pb2.py` (definisi pesan) dan `service_pb2_grpc.py` (stub server dan client).

Karena kontraknya eksplisit, server dan client wajib memakai `.proto` serta hasil kompilasi yang sama. Perubahan kontrak harus dilakukan di `.proto`, lalu dikompilasi ulang; berkas hasil kompilasi tidak boleh diedit langsung. Untuk respons yang berisi banyak data, pesan dapat memakai `repeated`, misalnya `repeated SdmMessage records = 1`.

### 2.4 Perbandingan REST, GraphQL, dan gRPC

| Aspek             | REST                 | GraphQL                            | gRPC                                        |
| ----------------- | -------------------- | ---------------------------------- | ------------------------------------------- |
| Kontrak           | URL + metode HTTP    | Schema GraphQL                     | `.proto`                                    |
| Format data       | JSON                 | JSON                               | Protocol Buffers (biner)                    |
| Jumlah endpoint   | Banyak               | Satu (`/graphql`)                  | Satu service per `.proto`                   |
| Pemilihan field   | Ditentukan server    | Ditentukan client                  | Ditentukan kontrak                          |
| Kebutuhan tooling | Rendah               | Sedang                             | Tinggi (kompilasi stub)                     |
| Cocok untuk       | API publik sederhana | Frontend yang butuh data fleksibel | Komunikasi antar-service berperforma tinggi |

---

## 3. Alat dan Bahan

- macOS (Apple Silicon) dengan Python 3.14.5 yang dikelola `uv` 0.13.0
- `uv` untuk pin Python, virtual environment, dan instalasi paket
- `strawberry-graphql` 0.315.5, `gql` 4.0.0, `aiohttp`
- `grpcio` 1.80.0, `grpcio-tools` 1.80.0, `protobuf` 6.33.6
- `sqlmodel` 0.0.38 dan SQLAlchemy 2.0.49
- SQLite 3.54.1
- Basis data `departemen-sdm.db` dari Modul 8 dan `inventaris.db` hasil tugas Modul 8
- VS Code, terminal, dan peramban web

---

## 4. Langkah Pengerjaan

### 4.1 Menyiapkan empat virtual environment

Direktori `src` berisi dua layanan, masing-masing dengan folder `server` dan `client`. Saya menyiapkan empat virtual environment terpisah agar dependensi server GraphQL, client GraphQL, server gRPC, dan client gRPC tidak saling bercampur.

Modul memakai pin `cpython-3.14.5-linux-x86_64-gnu`. Karena saya bekerja di macOS, pin tersebut saya ganti menjadi `3.14.5` agar `uv` memilih build macOS yang sesuai.

```bash
cd 09/src
for d in graphql/server graphql/client grpc/server grpc/client; do
  (cd "$d" && rm -f .python-version \
    && uv python pin 3.14.5 --managed-python \
    && uv venv --clear \
    && source .venv/bin/activate \
    && uv pip install -r requirements.txt)
done
```

Setiap direktori memiliki `.venv` dan `.python-version` sendiri. Struktur akhirnya terlihat pada gambar berikut.

![Instalasi paket GraphQL dan gRPC](images/02-install-paket-GraphQL-dan-gRPC.png)

![Pengecekan instalasi uv dan Python](images/01-cek-Instalasi-uv-dan-python.png)

### 4.2 Menulis GraphQL server

Server GraphQL memakai `departemen-sdm.db` yang sudah dibuat pada Modul 8. Model `Sdm` dipetakan ke tabel `sdm`, lalu resolver `get_sdms()` mengambil seluruh baris dengan `select(Sdm)`.

```python
import typing
import strawberry
from sqlmodel import Field, Session, SQLModel, create_engine, select

@strawberry.type
class Sdm(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    npp: str
    nama: str

engine = create_engine("sqlite:///departemen-sdm.db")

def get_sdms():
    with Session(engine) as session:
        statement = select(Sdm)
        results = session.exec(statement).all()
    return results

@strawberry.type
class Query:
    sdms: typing.List[Sdm] = strawberry.field(resolver=get_sdms)

schema = strawberry.Schema(query=Query)
```

![Kode GraphQL server](images/03-code-GraphQL-server.png)

### 4.3 Menjalankan GraphQL server

Server dijalankan dari direktori `graphql/server` dengan virtual environment aktif.

```bash
source .venv/bin/activate
strawberry dev graphql-server
```

Keluaran yang muncul adalah `Running strawberry on http://0.0.0.0:8000/graphql`. Server ini harus tetap hidup selama client diuji.

![Menjalankan GraphQL server](images/04-jalankan-GraphQL-server.png)

### 4.4 Menguji query melalui GraphiQL

GraphiQL dapat dibuka di `http://localhost:8000/graphql`. Saya menulis query berikut, lalu menekan tombol _play_.

```graphql
{
  sdms {
    id
    npp
    nama
  }
}
```

Hasilnya berupa JSON berisi tiga karyawan: `Karyawan 1`, `Karyawan 2`, dan `Karyawan 3`. Perhatikan bahwa respons hanya memuat field yang diminta, sesuai prinsip GraphQL.

![Query GraphQL melalui GraphiQL](images/05-GraphiQL-query-sdms.png)

### 4.5 Menjalankan GraphQL client

Client memakai pustaka `gql` dengan transport `AIOHTTPTransport` ke `http://localhost:8000/graphql`.

```python
import asyncio

from gql import Client, gql
from gql.transport.aiohttp import AIOHTTPTransport

async def main():
    transport = AIOHTTPTransport(url="http://localhost:8000/graphql")
    client = Client(transport=transport)

    query = gql(
        """
        query getSdms {
          sdms {
            id
            npp
            nama
          }
        }
    """
    )

    async with client as session:
        result = await session.execute(query)
        print(result)

asyncio.run(main())
```

![Kode GraphQL client](images/06-code-GraphQL-client.png)

Client dijalankan dari direktori `graphql/client`:

```bash
source .venv/bin/activate
python graphql-client.py
```

Keluaran yang diperoleh:

```text
{'sdms': [{'id': 1, 'npp': '112233', 'nama': 'Karyawan 1'},
          {'id': 2, 'npp': '223344', 'nama': 'Karyawan 2'},
          {'id': 3, 'npp': '334455', 'nama': 'Karyawan 3'}]}
```

![Keluaran GraphQL client](images/07-output-GraphQL-client.png)

### 4.6 Menulis dan mengompilasi `service.proto`

Kontrak gRPC untuk mengambil satu data SDM berdasarkan `id` ditulis sebagai berikut.

```proto
syntax = "proto3";

package mydb;

message SdmRequest {
  int32 id = 1;
}

message SdmResponse {
  int32 id = 1;
  string npp = 2;
  string nama = 3;
}

service SdmService {
  rpc GetSdm (SdmRequest) returns (SdmResponse);
}
```

![Kode service.proto](images/08-code-service-proto.png)

Kompilasi dijalankan dari direktori `grpc/server`:

```bash
python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. service.proto
```

Hasilnya dua berkas: `service_pb2.py` dan `service_pb2_grpc.py`. Keduanya tidak diedit manual; perubahan dilakukan di `.proto` lalu dikompilasi ulang.

![Kompilasi service.proto](images/09-kompilasi-proto.png)

### 4.7 Menulis gRPC server

Server membuka port `50051`, mengakses SQLite melalui SQLModel, lalu mengembalikan `SdmResponse`. Jika `id` tidak ditemukan, server mengeset status `NOT_FOUND` beserta detail `User not found`.

```python
import grpc
from concurrent import futures
from sqlmodel import Field, Session, SQLModel, create_engine, select

import service_pb2
import service_pb2_grpc

class Sdm(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    npp: str
    nama: str

engine = create_engine("sqlite:///departemen-sdm.db")

class SdmServiceServicer(service_pb2_grpc.SdmServiceServicer):
    def GetSdm(self, request, context):
        with Session(engine) as session:
            statement = select(Sdm).where(Sdm.id == request.id)
            results = session.exec(statement)
            sdm_result = results.first()
            if sdm_result is None:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details("User not found")
                return service_pb2.SdmResponse()

            return service_pb2.SdmResponse(
                id=sdm_result.id,
                npp=sdm_result.npp,
                nama=sdm_result.nama,
            )

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    service_pb2_grpc.add_SdmServiceServicer_to_server(SdmServiceServicer(), server)
    server.add_insecure_port("[::]:50051")
    print("Server started. Listening on port 50051...")
    server.start()
    server.wait_for_termination()

if __name__ == "__main__":
    serve()
```

![Kode gRPC server](images/10-code-gRPC-server.png)

Server dijalankan dengan:

```bash
source .venv/bin/activate
python server.py
```

![Menjalankan gRPC server](images/11-jalankan-gRPC-server.png)

### 4.8 Menjalankan gRPC client

Client membuat channel ke `localhost:50051`, lalu memanggil `GetSdm` dua kali: untuk `id=1` yang ada dan `id=10000` yang tidak ada.

```python
import grpc
import service_pb2
import service_pb2_grpc

def run_client():
    with grpc.insecure_channel("localhost:50051") as channel:
        stub = service_pb2_grpc.SdmServiceStub(channel)

        request = service_pb2.SdmRequest(id=1)
        try:
            response = stub.GetSdm(request)
            print(f"Sdm Name: {response.nama}")
        except grpc.RpcError as e:
            print(f"Error: {e.code()} - {e.details()}")

        request_not_found = service_pb2.SdmRequest(id=10000)
        try:
            response = stub.GetSdm(request_not_found)
            print(f"Sdm Name: {response.nama}")
        except grpc.RpcError as e:
            print(f"Error: {e.code()} - {e.details()}")

if __name__ == "__main__":
    run_client()
```

![Kode gRPC client](images/12-code-gRPC-client.png)

Keluaran yang diperoleh:

```text
Sdm Name: Karyawan 1
Error: StatusCode.NOT_FOUND - User not found
```

![Keluaran gRPC client](images/13-output-gRPC-client.png)

### 4.9 Tugas 1: GraphQL endpoint untuk tabel `produk`

Tugas memakai `inventaris.db` dari Modul 8. Tabel `produk` memiliki satu _primary key_ serta tipe `INT`, `CHAR`, `VARCHAR`, `BOOLEAN`, dan `FLOAT`.

```sql
CREATE TABLE produk (
    id INTEGER PRIMARY KEY,
    kode_sku CHAR(6),
    nama_produk VARCHAR(100),
    stok INT,
    harga FLOAT,
    tersedia BOOLEAN
);
```

Berkas basis data disalin ke direktori server GraphQL, lalu dibuat `tugas-graphql.py`:

```python
import typing
import strawberry
from sqlmodel import Field, Session, SQLModel, create_engine, select

@strawberry.type
class Produk(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    kode_sku: str
    nama_produk: str
    stok: int
    harga: float
    tersedia: bool

engine = create_engine("sqlite:///inventaris.db")

def get_produks():
    with Session(engine) as session:
        return session.exec(select(Produk)).all()

@strawberry.type
class Query:
    produks: typing.List[Produk] = strawberry.field(resolver=get_produks)

schema = strawberry.Schema(query=Query)
```

![Kode GraphQL untuk tabel produk](images/14-Tugas-GraphQL-code-produk.png)

Server dijalankan dengan `strawberry dev tugas-graphql`, lalu query berikut dieksekusi di GraphiQL:

```graphql
{
  produks {
    id
    kodeSku
    namaProduk
    stok
    harga
    tersedia
  }
}
```

Strawberry mengubah nama field Python `kode_sku` dan `nama_produk` menjadi `kodeSku` dan `namaProduk` pada schema GraphQL. Hasil query menampilkan lima produk, termasuk `tersedia: false` untuk `PRD003`.

![Query GraphQL tabel produk](images/15-Tugas-GraphQL-query-produk.png)

Client untuk tugas ini memakai pola yang sama dengan client sebelumnya:

```python
import asyncio

from gql import Client, gql
from gql.transport.aiohttp import AIOHTTPTransport

async def main():
    transport = AIOHTTPTransport(url="http://localhost:8000/graphql")
    client = Client(transport=transport)

    query = gql(
        """
        query {
          produks {
            id
            kodeSku
            namaProduk
            stok
            harga
            tersedia
          }
        }
    """
    )

    async with client as session:
        result = await session.execute(query)
        print(result)

asyncio.run(main())
```

Keluaran client menampilkan seluruh lima produk beserta tipe datanya.

![Keluaran client GraphQL tabel produk](images/16-Tugas-GraphQL-output-client.png)

### 4.10 Tugas 2: gRPC service untuk tabel `produk`

Kontrak `produk.proto` dibuat untuk mengambil satu produk berdasarkan `id`.

```proto
syntax = "proto3";

package mydb;

message ProdukRequest {
  int32 id = 1;
}

message ProdukMessage {
  int32 id = 1;
  string kode_sku = 2;
  string nama_produk = 3;
  int32 stok = 4;
  double harga = 5;
  bool tersedia = 6;
}

message ProdukResponse {
  ProdukMessage produk = 1;
}

service ProdukService {
  rpc GetProduk (ProdukRequest) returns (ProdukResponse);
}
```

Kompilasi menghasilkan `produk_pb2.py` dan `produk_pb2_grpc.py`.

```bash
python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. produk.proto
```

![Kontrak produk.proto](images/17-Tugas-gRPC-proto-produk.png)

Server `tugas-server.py` memetakan tabel `produk` ke SQLModel, lalu mengembalikan satu baris sebagai `ProdukMessage`.

```python
import grpc
from concurrent import futures
from sqlmodel import Field, Session, SQLModel, create_engine, select

import produk_pb2
import produk_pb2_grpc

class Produk(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    kode_sku: str
    nama_produk: str
    stok: int
    harga: float
    tersedia: bool

engine = create_engine("sqlite:///inventaris.db")

class ProdukServiceServicer(produk_pb2_grpc.ProdukServiceServicer):
    def GetProduk(self, request, context):
        with Session(engine) as session:
            row = session.exec(select(Produk).where(Produk.id == request.id)).first()
            if row is None:
                context.set_code(grpc.StatusCode.NOT_FOUND)
                context.set_details("Produk not found")
                return produk_pb2.ProdukResponse()
            return produk_pb2.ProdukResponse(produk=produk_pb2.ProdukMessage(
                id=row.id,
                kode_sku=row.kode_sku,
                nama_produk=row.nama_produk,
                stok=row.stok,
                harga=row.harga,
                tersedia=row.tersedia,
            ))

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    produk_pb2_grpc.add_ProdukServiceServicer_to_server(ProdukServiceServicer(), server)
    server.add_insecure_port("[::]:50051")
    print("Server started. Listening on port 50051...")
    server.start()
    server.wait_for_termination()

if __name__ == "__main__":
    serve()
```

![Menjalankan gRPC server tabel produk](images/18-Tugas-gRPC-server.png)

Client `tugas-client.py` meminta produk dengan `id=1`:

```python
import grpc
import produk_pb2
import produk_pb2_grpc

with grpc.insecure_channel("localhost:50051") as channel:
    stub = produk_pb2_grpc.ProdukServiceStub(channel)
    try:
        response = stub.GetProduk(produk_pb2.ProdukRequest(id=1))
        p = response.produk
        print(f"{p.id} | {p.kode_sku} | {p.nama_produk} | {p.stok} | {p.harga} | {p.tersedia}")
    except grpc.RpcError as e:
        print(f"Error: {e.code()} - {e.details()}")
```

![Kode client gRPC tabel produk](images/20-Tugas-gRPC-code-client.png)

Keluaran yang diperoleh:

```text
1 | PRD001 | Keyboard | 15 | 1250000.0 | True
```

![Keluaran client gRPC tabel produk](images/19-Tugas-gRPC-output-client.png)

---

## 5. Hasil Praktikum

1. GraphQL server berhasil berjalan di `http://0.0.0.0:8000/graphql` dengan perintah `strawberry dev graphql-server`.
2. Query `sdms` melalui GraphiQL mengembalikan tiga data karyawan dari `departemen-sdm.db`.
3. GraphQL client berhasil mengambil seluruh data SDM dan mencetaknya sebagai dictionary Python.
4. Kompilasi `service.proto` menghasilkan `service_pb2.py` dan `service_pb2_grpc.py`.
5. gRPC server berhasil _listen_ pada port `50051`, dan client menerima `Sdm Name: Karyawan 1` untuk `id=1`.
6. Permintaan `id=10000` menghasilkan `StatusCode.NOT_FOUND - User not found`, sesuai penanganan error pada server.
7. Tugas 1 berhasil: endpoint GraphQL `produks` mengembalikan lima data dari tabel `produk` di `inventaris.db`, dengan field `kodeSku` dan `namaProduk` mengikuti konvensi camelCase GraphQL.
8. Tugas 2 berhasil: gRPC `GetProduk` mengembalikan satu data produk (`1 | PRD001 | Keyboard | 15 | 1250000.0 | True`).

Seluruh bukti pengerjaan dilampirkan pada bagian 4 (gambar 01–20).

---

## 6. Analisis

Praktikum ini memperlihatkan dua cara berbeda untuk mengikat client dan server. Pada GraphQL, kontraknya berupa schema yang dapat diintrospeksi. Client mengirim query dan memilih field sendiri, sehingga satu endpoint `/graphql` cukup untuk berbagai kebutuhan. Di sini saya melihat langsung bahwa respons `sdms` hanya berisi `id`, `npp`, dan `nama` karena hanya itu yang diminta. Fleksibilitas ini nyaman untuk frontend, tetapi membuat server harus lebih hati-hati: query yang terlalu dalam atau terlalu lebar bisa membebani basis data, sehingga produksi biasanya memerlukan pembatasan _depth_, _complexity_, dan _timeout_.

Pada gRPC, kontraknya berupa `.proto` yang dikompilasi menjadi stub. Client tidak bebas memilih field; bentuk request dan response sudah ditetapkan. Konsekuensinya lebih kaku, tetapi komunikasinya lebih efisien karena memakai Protocol Buffers biner di atas HTTP/2, dan tipe datanya diperiksa saat kompilasi. Praktikum juga menunjukkan bahwa berkas hasil kompilasi di sisi server dan client harus identik. Kalau `.proto` diubah tetapi stub lama masih dipakai, ketidakcocokan akan muncul saat runtime.

Beberapa hal teknis yang saya catat:

- `strawberry dev` menyatukan schema, server HTTP, dan GraphiQL dalam satu perintah. Ini mempermudah praktikum, tetapi untuk produksi server biasanya dijalankan dengan ASGI server dan konfigurasi tersendiri.
- Strawberry mengonversi nama field Python `snake_case` menjadi `camelCase` pada schema GraphQL. Karena itu query memakai `kodeSku`, bukan `kode_sku`.
- Pada gRPC, `repeated` diperlukan jika response harus memuat banyak record. Untuk tugas 2, saya memakai satu `ProdukMessage` karena modul meminta pengambilan salah satu data.
- Status `NOT_FOUND` dikirim melalui `context.set_code()` dan `context.set_details()`. Client menerimanya sebagai `grpc.RpcError`, sehingga error tidak perlu diparse dari string.
- Kedua layanan membaca basis data yang sama dari Modul 8, tetapi melalui jalur berbeda: GraphQL memakai resolver, gRPC memakai servicer. Ini menunjukkan bahwa lapisan akses data dapat dipakai ulang selama kontrak luarnya sesuai.
- SQLite masih memadai untuk praktikum, tetapi penulisannya mengunci seluruh berkas. Untuk layanan yang benar-benar terdistribusi dan menerima banyak permintaan tulis, SQLite perlu diganti basis data client-server tanpa mengubah kontrak GraphQL atau `.proto`.

---

## 7. Kendala dan Solusi

| Kendala                                                                               | Solusi                                                                                                                                   |
| ------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Modul memakai pin `cpython-3.14.5-linux-x86_64-gnu` yang tidak cocok di macOS         | Ganti dengan `uv python pin 3.14.5 --managed-python` agar `uv` memilih build macOS                                                       |
| GraphQL client gagal dengan `ConnectionRefusedError [Errno 61]` pada `localhost:8000` | Server GraphQL belum berjalan; jalankan `strawberry dev graphql-server` di terminal terpisah dan pastikan muncul `Running strawberry...` |
| Port 8000 sudah dipakai proses lain                                                   | Jalankan `strawberry dev graphql-server --port 8001`, lalu sesuaikan URL pada client                                                     |
| gRPC server gagal karena `NameError: user_pb2`                                        | Source modul memakai `user_pb2.SdmResponse()` pada cabang `NOT_FOUND`; diganti menjadi `service_pb2.SdmResponse()`                       |
| `IndentationError` pada `tugas-server.py`                                             | Blok di dalam `def serve():` belum diindentasi; dirapikan sehingga `server = grpc.server(...)` berada di dalam fungsi                    |
| Port 50051 sudah dipakai server gRPC sebelumnya                                       | Hentikan server lama dengan `Ctrl-C` sebelum menjalankan server baru                                                                     |
| Field `kode_sku` tidak dikenali pada query GraphQL                                    | Strawberry mengubahnya menjadi `kodeSku`; gunakan nama camelCase pada query                                                              |
| Judul halaman pertama modul tertulis "Modul 8"                                        | Footer dan isi modul menunjukkan Modul 9; laporan mengikuti nomor pertemuan 09                                                           |

---

## 8. Kesimpulan

1. GraphQL dan gRPC sama-sama dapat dipakai untuk membangun layanan pada arsitektur _microservices_, tetapi dengan trade-off yang berbeda. GraphQL unggul dalam fleksibilitas query, sedangkan gRPC unggul dalam kontrak yang ketat dan efisiensi serialisasi.
2. Strawberry memungkinkan GraphQL server dibangun dengan kode minimal: satu model SQLModel, satu resolver, satu schema, lalu dijalankan dengan `strawberry dev`.
3. gRPC memerlukan langkah tambahan berupa penulisan `.proto` dan kompilasi stub, tetapi hasilnya adalah kontrak yang eksplisit dan pemeriksaan tipe saat kompilasi.
4. Tugas 1 berhasil membuat endpoint GraphQL untuk tabel `produk` dan mengambil seluruh datanya melalui client.
5. Tugas 2 berhasil membuat `produk.proto`, mengompilasinya, menjalankan gRPC server, dan mengambil satu data produk melalui client.
6. Untuk pengembangan lanjutan, layanan perlu dilengkapi autentikasi, pembatasan kompleksitas query GraphQL, validasi masukan, serta basis data client-server agar layak digunakan pada sistem terdistribusi berskala nyata.

---

## 9. Referensi

1. Modul 9 — _GraphQL dan gRPC untuk Arsitektur Microservices_, Praktikum Sistem Terdistribusi dan Terdesentralisasi, Prodi Informatika, Universitas Teknologi Digital Indonesia. Penulis: Dr. Bambang Purnomosidi D. P.
2. Dokumentasi resmi Strawberry — <https://strawberry.rocks/>
3. Dokumentasi resmi gRPC — <https://grpc.io/docs/>
4. Dokumentasi Protocol Buffers — <https://protobuf.dev/>
5. Dokumentasi `gql` — <https://github.com/graphql-python/gql>
6. Dokumentasi SQLModel — <https://sqlmodel.tiangolo.com/>
7. Dokumentasi `uv` — <https://docs.astral.sh/uv/>
