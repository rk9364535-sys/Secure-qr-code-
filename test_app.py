import pytest
from app import generate_key, encrypt_data, decrypt_data

def test_encrypt_decrypt_success():
    message = "Hello QR"
    password = "secure123"

    payload = encrypt_data(message, password)
    decrypted = decrypt_data(payload, password)

    assert decrypted == message

def test_wrong_password_fails():
    message = "Secret"
    payload = encrypt_data(message, "rightpass")

    with pytest.raises(Exception):
        decrypt_data(payload, "wrongpass")
