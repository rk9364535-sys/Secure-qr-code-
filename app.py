import streamlit as st
import sqlite3
import os
import base64
import qrcode
import cv2
import numpy as np
from io import BytesIO
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.fernet import Fernet
from cryptography.hazmat.backends import default_backend

# ================= DATABASE =================

conn = sqlite3.connect("users.db", check_same_thread=False)
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS users(
    email TEXT PRIMARY KEY,
    salt BLOB,
    password_hash BLOB
)
""")
conn.commit()

# ================= SECURITY =================

def hash_password(password: str, salt: bytes):
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=300000,
        backend=default_backend()
    )
    return kdf.derive(password.encode())

def generate_key(password: str, salt: bytes):
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=300000,
        backend=default_backend()
    )
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))

def encrypt_data(message: str, password: str):
    salt = os.urandom(16)
    key = generate_key(password, salt)
    cipher = Fernet(key)
    encrypted = cipher.encrypt(message.encode())
    return base64.urlsafe_b64encode(salt + encrypted).decode()

def decrypt_data(payload: str, password: str):
    decoded = base64.urlsafe_b64decode(payload.encode())
    salt = decoded[:16]
    encrypted_text = decoded[16:]
    key = generate_key(password, salt)
    cipher = Fernet(key)
    return cipher.decrypt(encrypted_text).decode()

# ================= PAGE CONFIG =================

st.set_page_config(
    page_title="Secure QR Code Generator",
    page_icon="🔐",
    layout="wide"
)

# ================= ULTRA PREMIUM UI =================

st.markdown("""
<style>

/* Aurora Background */
.stApp {
    background: radial-gradient(circle at 20% 30%, #1f005c, transparent 40%),
                radial-gradient(circle at 80% 70%, #000046, transparent 40%),
                radial-gradient(circle at 50% 50%, #2c003e, #000000 80%);
    background-size: 200% 200%;
    animation: aurora 15s ease infinite;
    color: white;
}

@keyframes aurora {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

/* Premium Animated Title */
.premium-title {
    text-align: center;
    font-size: 55px;
    font-weight: 900;
    background: linear-gradient(-45deg, #00f2ff, #ff00ff, #00ff99, #00f2ff);
    background-size: 300%;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: animate 6s ease infinite;
}

@keyframes animate {
    0% { background-position: 0% }
    50% { background-position: 100% }
    100% { background-position: 0% }
}

/* Glass Card */
.card {
    background: rgba(255,255,255,0.05);
    padding: 35px;
    border-radius: 25px;
    backdrop-filter: blur(20px);
    border: 1px solid rgba(255,255,255,0.15);
    box-shadow: 0 0 50px rgba(0,255,255,0.3);
}

/* Neon Buttons */
.stButton>button {
    background: linear-gradient(45deg, #00f2ff, #ff00ff);
    border: none;
    border-radius: 15px;
    color: white;
    font-weight: bold;
    height: 3em;
    width: 100%;
    box-shadow: 0 0 25px #00f2ff;
    transition: 0.3s;
}

.stButton>button:hover {
    transform: scale(1.05);
    box-shadow: 0 0 45px #ff00ff;
}

/* Input Styling */
.stTextInput>div>div>input,
.stTextArea textarea {
    background: rgba(255,255,255,0.05);
    border-radius: 12px;
    color: white;
    border: 1px solid #00f2ff;
}

</style>
""", unsafe_allow_html=True)

# ================= SESSION =================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# ================= AUTH SYSTEM =================

if not st.session_state.logged_in:

    st.markdown('<div class="premium-title">🔐 Secure QR generator</div>', unsafe_allow_html=True)
    st.write("")

    option = st.radio("Select Option", ["Login", "Register"])

    if option == "Register":
        st.markdown('<div class="card">', unsafe_allow_html=True)
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")

        if st.button("Create Account"):
            if email and password:
                salt = os.urandom(16)
                password_hash = hash_password(password, salt)
                try:
                    c.execute("INSERT INTO users VALUES (?, ?, ?)",
                              (email, salt, password_hash))
                    conn.commit()
                    st.success("Account created! Please login.")
                except:
                    st.error("Email already exists.")
            else:
                st.warning("Fill all fields.")
        st.markdown('</div>', unsafe_allow_html=True)

    if option == "Login":
        st.markdown('<div class="card">', unsafe_allow_html=True)
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_pass")

        if st.button("Login"):
            c.execute("SELECT salt, password_hash FROM users WHERE email=?", (email,))
            user = c.fetchone()

            if user:
                salt, stored_hash = user
                if hash_password(password, salt) == stored_hash:
                    st.session_state.logged_in = True
                    st.session_state.user_email = email
                    st.success("Login successful!")
                    st.rerun()
                else:
                    st.error("Incorrect password.")
            else:
                st.error("User not found.")
        st.markdown('</div>', unsafe_allow_html=True)

# ================= MAIN DASHBOARD =================

else:

    st.markdown('<div class="premium-title">🔐 Secure QR Generator</div>', unsafe_allow_html=True)
    st.write(f"Welcome, {st.session_state.user_email}")

    if st.button("Logout"):
        st.session_state.logged_in = False
        st.rerun()

    tab1, tab2 = st.tabs(["Generate QR", "Decrypt QR"])

    # Generate
    with tab1:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        message = st.text_area("Enter Secret Message")
        password = st.text_input("Encryption Password", type="password")

        if st.button("Generate Secure QR"):
            if message and password:
                encrypted_payload = encrypt_data(message, password)
                qr = qrcode.make(encrypted_payload)

                buf = BytesIO()
                qr.save(buf, format="PNG")

                st.success("QR Generated Successfully!")
                st.image(buf)
                st.download_button("Download QR", buf.getvalue(), "secure_qr.png")
            else:
                st.warning("Enter all fields.")
        st.markdown('</div>', unsafe_allow_html=True)

    # Decrypt
    with tab2:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        uploaded_file = st.file_uploader("Upload QR Image", type=["png","jpg","jpeg"])
        dec_password = st.text_input("Enter Decryption Password", type="password")

        if uploaded_file and dec_password:
            file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
            img = cv2.imdecode(file_bytes, 1)

            detector = cv2.QRCodeDetector()
            data, _, _ = detector.detectAndDecode(img)

            if data:
                try:
                    decrypted_message = decrypt_data(data, dec_password)
                    st.success("Decryption Successful!")
                    st.info(decrypted_message)
                except:
                    st.error("Incorrect password or corrupted QR.")
            else:
                st.error("No QR detected.")
        st.markdown('</div>', unsafe_allow_html=True)
