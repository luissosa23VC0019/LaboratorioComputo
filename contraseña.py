import bcrypt

password = "12345678".encode('utf-8')
hash = bcrypt.hashpw(password, bcrypt.gensalt())

print(hash.decode())