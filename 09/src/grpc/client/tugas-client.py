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