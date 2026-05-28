# 🏎️ Virtual Steering Wheel Controller (Hand Tracking)

Sistem kontrol kemudi virtual berbasis **Computer Vision (OpenCV + MediaPipe)** untuk mensimulasikan roda kemudi mobil secara dinamis. Proyek ini dirancang untuk mendukung pengujian mandiri melalui game dummy bawaan (Pygame) serta pengendalian game balap PC populer (seperti *Forza Horizon*, *Trackmania*, dll.) menggunakan emulasi keyboard PWM (Pulse Width Modulation) agar input terasa progresif (analog-like).

---

## ✨ Fitur Utama

- **🧠 Pelacakan Tangan Stabil (Palm Center Averaging)**
  Menggunakan rata-rata koordinat dari 5 landmark telapak tangan (pergelangan tangan dan pangkal semua jari) untuk meredam kebisingan deteksi (*jitter*).
- **📉 Penyaringan EMA (Exponential Moving Average)**
  Menerapkan low-pass filter pada sudut kemudi dan jarak tangan agar putaran roda kemudi terasa sangat halus dan alami.
- **🎯 Dynamic Floating Steering Center**
  Pusat roda kemudi mendeteksi posisi tangan secara dinamis. Anda bebas menaikkan, menurunkan, atau menggeser posisi memegang kemudi tanpa terikat koordinat statis di layar.
- **🛡️ Enforce Strict 2-Hand Safety Safeguard**
  Demi keamanan dan kontrol penuh, mobil otomatis mengerem/berhenti jika salah satu atau kedua tangan dilepas dari roda kemudi.
- **⚙️ PWM Progresif (Throttle & Steering)**
  Mensimulasikan tombol keyboard menjadi sinyal analog melalui ketukan cepat dengan frekuensi PWM (Pulse Width Modulation). Ini mencegah roda selip saat berbelok tajam atau akselerasi penuh di Forza.
- **🛑 Custom Quit Key**
  Menggunakan tombol `Q` (bukan `ESC`) untuk keluar dari loop deteksi kamera agar tidak bentrok dengan menu pause bawaan pada game eksternal.

---

## 🛠️ Tech Stack & Dependensi

Proyek ini dibangun menggunakan Python 3.12 dengan dependensi berikut:
- **`opencv-python`** - Membaca frame webcam dan merender visual overlay kemudi.
- **`mediapipe`** (Direkomendasikan versi `0.10.14`) - Mendeteksi landmark tangan secara *real-time*.
- **`pygame`** - Menjalankan simulator game dummy jalan raya.
- **`pydirectinput`** - Mengirimkan input keyboard tingkat rendah (DirectInput) yang kompatibel dengan game PC DirectX.

---

## 🚀 Panduan Instalasi

1. **Clone Repositori** ke komputer Anda.
2. **Instal Dependensi** melalui terminal/command prompt:
   ```bash
   pip install opencv-python mediapipe==0.10.14 pygame pydirectinput
   ```

---

## 🎮 Cara Menjalankan Aplikasi

> ⚠️ **PENTING (Untuk Forza / Game Eksternal)**: Buka Terminal/Command Prompt Anda sebagai **Administrator** (Run as Administrator) sebelum menjalankan skrip, agar emulasi tombol `pydirectinput` dapat diterima oleh game DirectX yang memiliki proteksi input.

Jalankan program utama:
```powershell
py -3.12 main.py
```

### Jendela Menu Konsol:
Setelah dijalankan, Anda akan melihat menu pilihan mode:
```text
======================================================
   V I R T U A L   S T E E R I N G   W H E E L
======================================================
1. [DUMMY GAME]     - Jalankan Pygame road game (Testing Mode)
2. [EXTERNAL GAME]  - Kontrol game balap PC standar (Forza, dll.)
3. [SELECT CAMERA]  - Pilih kamera aktif (Default: Index 0)
4. [EXIT]           - Keluar aplikasi
======================================================
```

---

## 🕹️ Panduan Kontrol & Kalibrasi

1. **Jarak Ideal**: Jaga jarak tangan sekitar **50–80 cm** dari webcam.
2. **Kalibrasi Awal**: Ketika kamera aktif, rentangkan kedua tangan sejajar seolah memegang setir mobil. Sistem akan mengkalibrasi posisi netral dalam waktu kurang dari 0.2 detik (indikator Beep akan berbunyi jika sukses).
3. **Mengemudi (Steering)**: 
   - Putar tangan Anda searah jarum jam (tangan kanan turun, tangan kiri naik) untuk berbelok **Kanan**.
   - Putar tangan Anda berlawanan arah jarum jam (tangan kiri turun, tangan kanan naik) untuk berbelok **Kiri**.
4. **Gas (Throttle)**: Tarik kedua tangan Anda lebih dekat ke badan (menjauhi kamera / memperpendek jarak tangan di layar).
5. **Rem / Mundur (Brake)**: Dorong kedua tangan Anda lurus ke depan mendekati kamera.
6. **Keluar Loop**: Tekan tombol **`Q`** pada jendela webcam untuk kembali ke menu konsol.

---

## 📂 Struktur Berkas

- [main.py](file:///d:/Kodingan/python/sensor-tangan-mobil/main.py) - Titik masuk utama aplikasi (pilihan menu konsol).
- [config.py](file:///d:/Kodingan/python/sensor-tangan-mobil/config.py) - Berisi semua konfigurasi kamera, sudut sensitivitas, zona mati kemudi (*deadzone*), dan pemetaan tombol game.
- [hand_tracker.py](file:///d:/Kodingan/python/sensor-tangan-mobil/hand_tracker.py) - Logika pelacakan tangan MediaPipe, perhitungan sudut kemudi, kalibrasi mengambang, filter EMA, dan penggambaran overlay setir.
- [external_game.py](file:///d:/Kodingan/python/sensor-tangan-mobil/external_game.py) - Pengontrol emulasi input keyboard PWM untuk mengirimkan ketukan tombol progresif ke sistem operasi.
- [dummy_game.py](file:///d:/Kodingan/python/sensor-tangan-mobil/dummy_game.py) - Simulator game retro-cyberpunk jalan raya sederhana untuk menguji fungsionalitas kemudi virtual secara lokal.
- [test_all.py](file:///d:/Kodingan/python/sensor-tangan-mobil/test_all.py) - Kumpulan unit test otomatis untuk memverifikasi logika emulasi PWM, status controller, dan kalkulasi kemudi.
