
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
from io import BytesIO
import qrcode


from crypto_utils import encrypt_data, decrypt_data

def test_full_qr_flow():
    message = "Integration Test Message"
    password = "test123"

    # 1. Encrypt
    payload = encrypt_data(message, password)

    # 2. Generate QR
    qr_img = qrcode.make(payload)
    buf = BytesIO()
    qr_img.save(buf, format="PNG")

    # 3. Convert QR to OpenCV image
    img_array = np.frombuffer(buf.getvalue(), dtype=np.uint8)
    img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

    # 4. Read QR
    detector = cv2.QRCodeDetector()
    data, _, _ = detector.detectAndDecode(img)

    # 5. Decrypt
    decrypted = decrypt_data(data, password)

    assert decrypted == message
