# Webcam QR scanner that calls the Flask API to borrow/return books
import cv2
from pyzbar import pyzbar
import json
import requests
import time

SERVER = "http://127.0.0.1:5000"

def decode_qr(frame):
    barcodes = pyzbar.decode(frame)
    for barcode in barcodes:
        try:
            data = barcode.data.decode("utf-8")
            payload = json.loads(data)
            return payload
        except Exception:
            continue
    return None

def prompt(msg):
    print(f"[Scanner] {msg}")

def scan_loop():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Cannot open webcam")
        return

    mode = "idle"
    cached_book = None
    cached_member = None

    prompt("Press 'b' to start Borrow (scan book then member). Press 'm' to set Member. Press 'Enter' to confirm. 'q' to quit.")
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        cv2.imshow("QR Scanner - Library", frame)
        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break
        elif key == ord('b'):
            mode = "borrow"
            cached_book = None
            cached_member = None
            prompt("Borrow mode: scan a Book QR.")
        elif key == ord('m'):
            mode = "member"
            prompt("Member mode: scan a Member QR to set current member.")
        elif key == 13:  # Enter
            if cached_book and cached_member:
                # do borrow
                r = requests.post(f"{SERVER}/api/borrow", json={"book_id": cached_book['id'], "member_id": cached_member['id']})
                print("Borrow ->", r.status_code, r.text)
                cached_book = None
                # keep member cached to allow multiple borrows
            elif cached_book and not cached_member:
                # do return
                r = requests.post(f"{SERVER}/api/return", json={"book_id": cached_book['id']})
                print("Return ->", r.status_code, r.text)
                cached_book = None
            else:
                prompt("Nothing to submit. Scan book and/or member.")

        payload = decode_qr(frame)
        if payload:
            if payload.get('type') == 'book':
                cached_book = payload
                prompt(f"Scanned Book: {payload.get('title')} (ID {payload.get('id')}). Press Enter to return OR scan a Member to borrow.")
                time.sleep(0.6)
            elif payload.get('type') == 'member':
                cached_member = payload
                prompt(f"Scanned Member: {payload.get('name')} (ID {payload.get('id')}). Press Enter to borrow (if a Book is scanned).")
                time.sleep(0.6)

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    scan_loop()
