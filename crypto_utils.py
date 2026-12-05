import base64
import os
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.fernet import Fernet
from cryptography.hazmat.backends import default_backend

def generate_key(password: str, salt: bytes):
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
        backend=default_backend()
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))

def encrypt_data(message: str, password: str):
    salt = os.urandom(16)
    key = generate_key(password, salt)
    cipher = Fernet(key)
    encrypted_data = cipher.encrypt(message.encode())
    payload = base64.urlsafe_b64encode(salt + encrypted_data).decode()
    return payload

def decrypt_data(payload: str, password: str):
    decoded_payload = base64.urlsafe_b64decode(payload.encode())
    salt = decoded_payload[:16]
    encrypted_text = decoded_payload[16:]
    key = generate_key(password, salt)
    cipher = Fernet(key)
    return cipher.decrypt(encrypted_text).decode()
