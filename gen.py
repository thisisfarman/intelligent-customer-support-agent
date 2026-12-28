import bcrypt
from getpass import getpass

password = getpass("Enter admin password: ")

hashed = bcrypt.hashpw(
    password.encode("utf-8"),
    bcrypt.gensalt()
)

print("\nCopy this hash:")
print(hashed.decode("utf-8"))