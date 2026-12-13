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
for t in("UTDI", "UTD1"):
    print(f"{t!r:8} -> {hashlib.sha256(t.encode()).hexdigest()}")