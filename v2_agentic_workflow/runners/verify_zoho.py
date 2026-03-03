#!/usr/bin/env python3
import os
import smtplib
from dotenv import load_dotenv

def test_zoho_connection():
    # Load .env from the root directory
    dotenv_path = os.path.join(os.path.dirname(__file__), '..', '.env')
    load_dotenv(dotenv_path)

    smtp_server = os.getenv("SMTP_SERVER", "smtppro.zoho.eu")
    smtp_port = int(os.getenv("SMTP_PORT", "465"))
    sender_email = os.getenv("SENDER_EMAIL")
    sender_password = os.getenv("SENDER_PASSWORD")

    print(f"--- Zoho Connection Test ---")
    print(f"Target Server: {smtp_server}:{smtp_port}")
    print(f"Sender Email:  {sender_email}")
    
    if not sender_password:
        print("❌ ERROR: SENDER_PASSWORD not found in .env file.")
        return

    try:
        print("Connecting to Zoho SMTP SSL...")
        with smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=10) as server:
            print("Connected. Attempting login...")
            server.login(sender_email, sender_password)
            print("✅ SUCCESS: Login verified. Your credentials are correct!")
    except smtplib.SMTPAuthenticationError:
        print("❌ ERROR: Authentication failed. Please check your password.")
    except Exception as e:
        print(f"❌ ERROR: Connection failed: {e}")

if __name__ == "__main__":
    test_zoho_connection()
