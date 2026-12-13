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