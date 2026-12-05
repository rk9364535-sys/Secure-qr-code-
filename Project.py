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
st.set_page_config(page_title="Secure QR Generator", page_icon="🔐", layout="wide")

# ================= CYBERPUNK UI =================
st.markdown("""
<style>

/* Background */
.stApp {
    background: radial-gradient(circle at center, #0f0f1a, #050510);
    color: #00ffff;
}

/* Grid Overlay */
.stApp::before {
    content: "";
    position: fixed;
    width: 100%;
    height: 100%;
    background-image: linear-gradient(rgba(0,255,255,0.05) 1px, transparent 1px),
                      linear-gradient(90deg, rgba(0,255,255,0.05) 1px, transparent 1px);
    background-size: 40px 40px;
}

/* Title */
.cyber-title {
    text-align: center;
    font-size: 50px;
    font-weight: bold;
    text-shadow: 0 0 20px #00ffff;
}

/* Card */
.card {
    background: rgba(0,0,0,0.7);
    padding: 25px;
    border-radius: 15px;
    border: 1px solid #00ffff;
    box-shadow: 0 0 25px #00ffff;
    margin-bottom: 20px;
}

/* Inputs */
.stTextInput input, .stTextArea textarea {
    background: #0f172a;
    color: #00ffff;
    border-radius: 10px;
    border: 1px solid #00ffff;
}

/* Buttons */
.stButton>button {
    background: transparent;
    border: 2px solid #00ffff;
    color: #00ffff;
    font-weight: bold;
    border-radius: 10px;
}

.stButton>button:hover {
    background: #00ffff;
    color: black;
    box-shadow: 0 0 20px #00ffff;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: #050510;
    border-right: 1px solid #00ffff;
}

/* Tabs */
button[data-baseweb="tab"] {
    color: #00ffff;
    font-weight: bold;
}

</style>
""", unsafe_allow_html=True)

# ================= SESSION =================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# ================= SIDEBAR =================
st.sidebar.title("⚡ Secure QR ")

menu = st.sidebar.radio(
    "Menu",
    ["Login", "Register"] if not st.session_state.logged_in else ["Dashboard", "Logout"]
)

# ================= REGISTER =================
if menu == "Register":
    st.markdown('<div class="cyber-title">Create Account</div>', unsafe_allow_html=True)
    st.markdown('<div class="card">', unsafe_allow_html=True)

    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    if st.button("Register"):
        if email and password:
            salt = os.urandom(16)
            password_hash = hash_password(password, salt)
            try:
                c.execute("INSERT INTO users VALUES (?, ?, ?)", (email, salt, password_hash))
                conn.commit()
                st.success("Account created! Please login.")
            except:
                st.error("Email already exists.")
        else:
            st.warning("Fill all fields.")

    st.markdown('</div>', unsafe_allow_html=True)

# ================= LOGIN =================
elif menu == "Login":
    st.markdown('<div class="cyber-title">Login</div>', unsafe_allow_html=True)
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

# ================= LOGOUT =================
elif menu == "Logout":
    st.session_state.logged_in = False
    st.success("Logged out successfully!")
    st.rerun()

# ================= MAIN =================
if not st.session_state.logged_in:
    st.markdown('<div class="cyber-title">⚡ Dashboard  ⚡</div>', unsafe_allow_html=True)
    st.info("Login from sidebar to continue")

# ================= DASHBOARD =================
else:
    st.markdown('<div class="cyber-title">⚡ Secure QR Code Generator ⚡</div>', unsafe_allow_html=True)
    st.write(f"Welcome, {st.session_state.user_email}")

    tab1, tab2 = st.tabs(["🔳 Generate QR Generator", "🔍 Decrypt QR"])

    # -------- GENERATE --------
    with tab1:
        st.markdown('<div class="card">', unsafe_allow_html=True)

        message = st.text_area("Enter Secret Message")
        password = st.text_input("Encryption Password", type="password")

        if st.button("Generate QR"):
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

    # -------- DECRYPT --------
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
