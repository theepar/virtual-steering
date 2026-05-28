# main.py
import os
import warnings
import logging

# Suppress TensorFlow, MediaPipe, and Protobuf warnings/logging to keep the console clean
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
warnings.filterwarnings('ignore', category=UserWarning, module='google.protobuf')
logging.getLogger('absl').setLevel(logging.ERROR)

import cv2
import time
import sys
import config
from hand_tracker import HandSteeringTracker
from dummy_game import DummyGame
from external_game import ExternalController

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def print_menu(camera_index):
    clear_screen()
    print(f"""
======================================================
     _  _  _  _  _    _  _  _    _  _       _  _      
    (_)(_)(_)(_)(_)  (_)(_)(_)  (_)(_)     (_)(_)     
          (_)           (_)     (_) (_)   (_) (_)     
          (_)           (_)     (_)  (_) (_)  (_)     
          (_)           (_)     (_)   (_)(_)  (_)     
          (_)         _ (_) _   (_)    (_)    (_)     
          (_)        (_)(_)(_)  (_)           (_)     
                                                      
   V I R T U A L   S T E E R I N G   W H E E L
======================================================
             .-------.
            .'    |    '.
           /   \\  |  /   \\
          |  --- (O) ---  |
           \\   /  |  \\   /
            '.    |    .'
              '-------'
======================================================
1. [DUMMY GAME]     - Run Pygame road game (Testing Mode)
2. [EXTERNAL GAME]  - Control standard PC racing games
3. [SELECT CAMERA]  - Choose active camera (Current: Index {camera_index})
4. [EXIT]           - Close application
======================================================
* Tips:
- Jaga jarak tangan sekitar 50-80 cm dari kamera.
- Rentangkan tangan seolah-olah memegang setir mobil.
- Gunakan kedua tangan untuk hasil pelacakan yang akurat.
======================================================
""")


def run_dummy_mode(camera_index):
    print(f"\n[+] Memulai Mode Dummy Game dengan Kamera Index {camera_index}...")
    
    # Initialize components
    tracker = HandSteeringTracker()
    game = DummyGame()
    
    cap = cv2.VideoCapture(camera_index)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)

    
    if not cap.isOpened():
        print("[!] ERROR: Kamera tidak dapat dibuka. Periksa koneksi webcam Anda.")
        input("\nTekan Enter untuk kembali ke menu...")
        return
        
    print("[+] Kamera berhasil dibuka!")
    print("[+] Game dimulai di jendela baru. Tekan ESC di jendela game untuk kembali.")
    
    running = True
    try:
        while running:
            ret, frame = cap.read()
            if not ret:
                print("[!] ERROR: Gagal membaca frame dari kamera.")
                break
                
            if config.FLIP_IMAGE:
                frame = cv2.flip(frame, 1)
                
            # Process frame for hand tracking
            tracking_info = tracker.process_frame(frame)
            
            # Render virtual wheel overlay on the frame
            overlayed_frame = tracker.draw_overlay(frame, tracking_info)
            
            # Run one game step (with camera frame as PiP)
            running = game.run_frame(
                steering_angle=tracking_info["angle"],
                hands_detected=tracking_info["hands_detected"],
                hand_distance=tracking_info["hand_distance"],
                camera_frame=overlayed_frame
            )
            
            # Show OpenCV window too so user can see tracking separately
            small_preview = cv2.resize(overlayed_frame, (320, 240))
            cv2.imshow("Webcam Steering Tracker", small_preview)
            if cv2.waitKey(1) & 0xFF == ord(config.KEY_QUIT.lower()):
                break
                
    finally:
        # Cleanup
        cap.release()
        cv2.destroyAllWindows()
        game.close()
        tracker.close()
        print("[+] Mode Dummy Game dihentikan.")
        time.sleep(1)

def run_external_mode(camera_index):
    print(f"\n[+] Memulai Mode Kontrol Game Eksternal dengan Kamera Index {camera_index}...")
    
    tracker = HandSteeringTracker()
    controller = ExternalController()
    
    cap = cv2.VideoCapture(camera_index)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAMERA_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAMERA_HEIGHT)

    
    if not cap.isOpened():
        print("[!] ERROR: Kamera tidak dapat dibuka. Periksa koneksi webcam Anda.")
        input("\nTekan Enter untuk kembali ke menu...")
        return
        
    print("[+] Kamera berhasil dibuka!")
    print("\n=================== PETUNJUK KONTROL ===================")
    print(f"- Gas                : '{config.KEY_GAS.upper()}' (Tarik tangan mendekati badan / ke belakang)")
    print(f"- Rem / Mundur       : '{config.KEY_BRAKE.upper()}' (Dorong tangan menjauhi badan / ke depan)")
    print("- Buka Game Balap favorit Anda di PC (seperti Trackmania, Need for Speed, dll.)")
    print("- Fokuskan kursor pada game tersebut.")
    print(f"- Tekan tombol '{config.KEY_QUIT.upper()}' pada jendela video pelacakan untuk menghentikan program.")
    print("========================================================")
    
    try:
        last_print_time = time.time()
        while True:
            ret, frame = cap.read()
            if not ret:
                print("[!] ERROR: Gagal membaca frame dari kamera.")
                break
                
            if config.FLIP_IMAGE:
                frame = cv2.flip(frame, 1)
                
            # Process tracking
            tracking_info = tracker.process_frame(frame)
            
            # Send key inputs to OS
            controller.update(
                steering_angle=tracking_info["angle"],
                hands_detected=tracking_info["hands_detected"],
                hand_distance=tracking_info["hand_distance"]
            )
            
            # Draw visual steering overlay
            overlayed_frame = tracker.draw_overlay(frame, tracking_info)
            
            # Debug log to console every 0.5s to verify keypress state
            if time.time() - last_print_time > 0.5:
                status_keys = controller.print_status()
                angle = tracking_info["angle"]
                hands = "Detected" if tracking_info["hands_detected"] else "Hands Off"
                print(f"[Tracker] Hands: {hands:9s} | Angle: {angle:+6.1f} | {status_keys}", end='\r')
                last_print_time = time.time()
                
            # Render video window
            small_preview = cv2.resize(overlayed_frame, (320, 240))
            cv2.imshow("Webcam Steering Tracker (Active Input Emulation)", small_preview)
            
            if cv2.waitKey(1) & 0xFF == ord(config.KEY_QUIT.lower()):
                break
                
    finally:
        # Safety cleanup - release keys so key doesn't get stuck pressed down!
        controller.release_all()
        cap.release()
        cv2.destroyAllWindows()
        tracker.close()
        print("\n[+] Mode Kontrol Game Eksternal dihentikan.")
        time.sleep(1)

def show_camera_preview(index):
    cap = cv2.VideoCapture(index)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    
    if not cap.isOpened():
        print(f"\n[!] Gagal membuka preview untuk Kamera Index {index}.")
        time.sleep(1.5)
        return False
        
    print(f"\n[+] Menampilkan jendela preview Kamera Index {index}...")
    print("[*] FOKUS pada jendela video 'Camera Preview' lalu:")
    print("    - Tekan [ENTER] untuk KONFIRMASI kamera ini.")
    print("    - Tekan [Q] untuk BATAL / memilih ulang.")
    
    confirmed = False
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("[!] Gagal membaca frame dari kamera.")
                break
                
            if config.FLIP_IMAGE:
                frame = cv2.flip(frame, 1)
                
            h, w, c = frame.shape
            overlay = frame.copy()
            # Draw semi-transparent header bar
            cv2.rectangle(overlay, (0, 0), (w, 60), (15, 15, 25), -1)
            cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)
            
            # Overlay instructions
            cv2.putText(frame, f"PREVIEW KAMERA: INDEKS {index}", (20, 25), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2, cv2.LINE_AA)
            cv2.putText(frame, "Tekan [ENTER] untuk Konfirmasi | [Q] untuk Batal", (20, 48), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
            
            cv2.imshow("Camera Preview", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == 13:  # Enter key
                confirmed = True
                break
            elif key == ord('q') or key == ord('Q'):
                confirmed = False
                break
    finally:
        cap.release()
        try:
            cv2.destroyWindow("Camera Preview")
        except Exception:
            pass
            
    return confirmed

def select_camera():
    clear_screen()
    print("======================================================")
    print("                 SELECT CAMERA INDEX                  ")
    print("======================================================")
    print("[+] Memindai kamera yang aktif pada sistem Anda...")
    available_cameras = []
    
    # Scan indices 0 to 4
    for index in range(5):
        cap = cv2.VideoCapture(index)
        if cap.isOpened():
            available_cameras.append(index)
            cap.release()
            
    if not available_cameras:
        print("[!] Tidak ada kamera yang terdeteksi secara otomatis.")
        print("[*] Anda dapat mengetik index secara manual atau tekan Enter untuk default ke 0.")
        val_input = input("Masukkan Index Kamera [0]: ").strip()
        if not val_input:
            selected_index = 0
        else:
            selected_index = int(val_input) if val_input.isdigit() else 0
            
        if show_camera_preview(selected_index):
            print(f"[+] Kamera Index {selected_index} dikonfirmasi!")
            time.sleep(1)
            return selected_index
        else:
            return 0
        
    # Multiple/single cameras found
    while True:
        clear_screen()
        print("======================================================")
        print("                 SELECT CAMERA INDEX                  ")
        print("======================================================")
        print(f"[+] Ditemukan {len(available_cameras)} kamera aktif:")
        for i, idx in enumerate(available_cameras):
            print(f"    [{i + 1}] Kamera Index {idx}")
        print("======================================================")
        
        choice = input(f"Pilih Nomor Pilihan (1-{len(available_cameras)}) atau ketik manual: ").strip()
        selected_index = None
        if not choice:
            selected_index = available_cameras[0]
        elif choice.isdigit():
            val = int(choice)
            if 1 <= val <= len(available_cameras):
                selected_index = available_cameras[val - 1]
            else:
                selected_index = val
        else:
            print("[!] Pilihan tidak valid. Silakan coba lagi.")
            time.sleep(1.5)
            continue
            
        # Show preview and confirm
        if show_camera_preview(selected_index):
            print(f"[+] Kamera Index {selected_index} dikonfirmasi!")
            time.sleep(1)
            return selected_index
        else:
            print("[*] Pemilihan kamera dibatalkan. Kembali ke daftar pilihan...")
            time.sleep(1.5)

def main():
    camera_index = config.CAMERA_INDEX
    while True:
        print_menu(camera_index)
        choice = input("Pilih Menu (1-4): ").strip()
        
        if choice == '1':
            run_dummy_mode(camera_index)
        elif choice == '2':
            run_external_mode(camera_index)
        elif choice == '3':
            camera_index = select_camera()
        elif choice == '4':
            clear_screen()
            print("\nTerima kasih telah menggunakan Virtual Steering Wheel! Sampai jumpa.\n")
            break
        else:
            print("[!] Pilihan tidak valid. Silakan masukkan angka 1, 2, 3, atau 4.")
            time.sleep(1.5)


if __name__ == "__main__":
    main()
