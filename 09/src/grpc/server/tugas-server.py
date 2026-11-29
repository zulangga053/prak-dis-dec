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