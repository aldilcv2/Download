import customtkinter as ctk
import yt_dlp
import threading
import queue
import os
import sys
import subprocess
import json
from tkinter import filedialog # Import untuk dialog folder

# --- Pengaturan Aplikasi ---
APP_NAME = "Video Downloader Universal"
VERSION = "1.1"
CONFIG_FILE = "config.json"

# --- Warna Tema (Opsional) ---
THEME_COLOR = "blue"

class DownloaderApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Pengaturan Jendela Utama ---
        self.title(f"{APP_NAME} v{VERSION}")
        self.geometry("650x550") # Sedikit lebih lebar untuk menampung path
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Inisialisasi tema dan mode warna
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme(THEME_COLOR)

        # Queue untuk komunikasi antar thread
        self.progress_queue = queue.Queue()
        
        # Muat path penyimpanan dari file konfigurasi
        self.save_path = self.load_config()

        # Membuat UI
        self.create_widgets()

        # Menjadwalkan pengecekan progress
        self.after(100, self.process_queue)

    def create_widgets(self):
        """Membuat dan menempatkan semua widget UI."""
        # Frame Utama
        self.main_frame = ctk.CTkFrame(self, corner_radius=15)
        self.main_frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(5, weight=1)

        # --- Judul Aplikasi ---
        self.title_label = ctk.CTkLabel(
            self.main_frame,
            text=APP_NAME,
            font=ctk.CTkFont(size=24, weight="bold")
        )
        self.title_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        # --- Input Link Video ---
        self.link_entry = ctk.CTkEntry(
            self.main_frame,
            placeholder_text="Tempelkan link video di sini (YouTube, TikTok, Instagram, dll.)",
            width=500,
            height=40,
            font=ctk.CTkFont(size=14)
        )
        self.link_entry.grid(row=1, column=0, padx=20, pady=10, sticky="ew")

        # --- Opsi Kualitas Video ---
        self.quality_frame = ctk.CTkFrame(self.main_frame)
        self.quality_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        self.quality_frame.grid_columnconfigure(1, weight=1)

        self.quality_label = ctk.CTkLabel(self.quality_frame, text="Kualitas:")
        self.quality_label.grid(row=0, column=0, padx=(10, 5), pady=10)

        self.quality_menu = ctk.CTkOptionMenu(
            self.quality_frame,
            values=["1080p", "720p", "480p", "360p", "Audio Saja (MP3)"],
            font=ctk.CTkFont(size=12)
        )
        self.quality_menu.set("720p")
        self.quality_menu.grid(row=0, column=1, padx=(5, 10), pady=10, sticky="ew")

        # --- PEMILIH LOKASI PENYIMPANAN (BARU) ---
        self.save_frame = ctk.CTkFrame(self.main_frame)
        self.save_frame.grid(row=3, column=0, padx=20, pady=10, sticky="ew")
        self.save_frame.grid_columnconfigure(0, weight=1)
        
        self.save_path_label = ctk.CTkLabel(self.save_frame, text=f"Lokasi: {self.save_path}", anchor="w", wraplength=400)
        self.save_path_label.grid(row=0, column=0, padx=(10, 5), pady=10, sticky="ew")

        self.browse_button = ctk.CTkButton(self.save_frame, text="Pilih Folder", command=self.browse_folder, width=120)
        self.browse_button.grid(row=0, column=1, padx=(5, 10), pady=10)

        # --- Tombol Download ---
        self.download_button = ctk.CTkButton(
            self.main_frame,
            text="Download",
            command=self.start_download_thread,
            height=45,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color=("green", "darkgreen"),
            hover_color=("darkgreen", "green")
        )
        self.download_button.grid(row=4, column=0, padx=20, pady=10, sticky="ew")

        # --- Status dan Progress Bar ---
        self.status_label = ctk.CTkLabel(self.main_frame, text="Status: Menunggu link...", font=ctk.CTkFont(size=12))
        self.status_label.grid(row=5, column=0, padx=20, pady=(10, 0), sticky="n")

        self.progress_bar = ctk.CTkProgressBar(self.main_frame, width=500)
        self.progress_bar.grid(row=6, column=0, padx=20, pady=(10, 20), sticky="ew")
        self.progress_bar.set(0)

        # --- Tombol Buka Folder ---
        self.open_folder_button = ctk.CTkButton(
            self.main_frame,
            text="Buka Folder Penyimpanan",
            command=self.open_download_folder,
            height=35,
            font=ctk.CTkFont(size=12)
        )
        self.open_folder_button.grid(row=7, column=0, padx=20, pady=(0, 20), sticky="ew")

    def browse_folder(self):
        """Membuka dialog untuk memilih folder penyimpanan."""
        initial_dir = self.save_path
        chosen_path = filedialog.askdirectory(initialdir=initial_dir, title="Pilih Folder Penyimpanan")
        
        if chosen_path:
            self.save_path = chosen_path
            self.save_config(self.save_path) # Simpan pilihan ke file config
            # Perbarui label di UI
            self.save_path_label.configure(text=f"Lokasi: {self.save_path}")
            self.status_label.configure(text=f"Status: Lokasi penyimpanan diubah ke {self.save_path}")

    def load_config(self):
        """Memuat path penyimpanan dari file config."""
        default_path = os.path.join(os.path.expanduser("~"), "Downloads")
        try:
            with open(CONFIG_FILE, 'r') as f:
                config = json.load(f)
                return config.get("save_path", default_path)
        except (FileNotFoundError, json.JSONDecodeError):
            # Jika file tidak ada atau rusak, buat file dengan path default
            self.save_config(default_path)
            return default_path

    def save_config(self, path):
        """Menyimpan path penyimpanan ke file config."""
        with open(CONFIG_FILE, 'w') as f:
            json.dump({"save_path": path}, f, indent=4)

    def start_download_thread(self):
        """Memulai proses download di thread terpisah."""
        url = self.link_entry.get()
        if not url:
            self.status_label.configure(text="Status: Error! Link tidak boleh kosong.")
            return

        self.download_button.configure(state="disabled")
        self.link_entry.configure(state="disabled")
        self.quality_menu.configure(state="disabled")
        self.browse_button.configure(state="disabled")
        self.progress_bar.set(0)
        self.status_label.configure(text="Status: Memulai unduhan...")

        download_thread = threading.Thread(
            target=self.download_video,
            args=(url, self.quality_menu.get()),
            daemon=True
        )
        download_thread.start()

    def download_video(self, url, quality):
        """Fungsi inti untuk mengunduh video menggunakan yt-dlp."""
        try:
            # Cek keberadaan FFmpeg jika diperlukan
            if quality != "Audio Saja (MP3)" and quality != "360p":
                if not shutil.which("ffmpeg"):
                    self.progress_queue.put("ERROR: FFmpeg tidak ditemukan. Silakan instal FFmpeg untuk mengunduh kualitas ini.")
                    return

            # Gunakan path yang sudah dipilih oleh pengguna
            download_path = self.save_path
            if not os.path.exists(download_path):
                os.makedirs(download_path)

            ydl_opts = {
                'outtmpl': os.path.join(download_path, '%(title)s.%(ext)s'),
                'progress_hooks': [self.my_hook],
                'quiet': True,
                'no_warnings': True,
            }

            if quality == "Audio Saja (MP3)":
                ydl_opts['format'] = 'bestaudio/best'
                ydl_opts['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }]
            else:
                format_selector = f'bestvideo[height<={quality.replace("p", "")}]+bestaudio/best[height<={quality.replace("p", "")}]'
                ydl_opts['format'] = format_selector

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            
            self.progress_queue.put("DONE")

        except Exception as e:
            self.progress_queue.put(f"ERROR: {str(e)}")

    def my_hook(self, d):
        """Hook untuk memantau progress dari yt-dlp."""
        if d['status'] == 'downloading':
            total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
            downloaded_bytes = d.get('downloaded_bytes', 0)
            if total_bytes > 0:
                percent = (downloaded_bytes / total_bytes) * 100
                self.progress_queue.put(percent)
        elif d['status'] == 'finished':
            self.progress_queue.put(100)

    def process_queue(self):
        """Memproses pesan dari queue dan memperbarui UI."""
        try:
            while True:
                msg = self.progress_queue.get_nowait()
                if msg == "DONE":
                    self.status_label.configure(text="Status: Unduhan Selesai! ✅")
                    self.progress_bar.set(1.0)
                    self.enable_ui()
                elif isinstance(msg, str) and msg.startswith("ERROR"):
                    self.status_label.configure(text=f"Status: {msg}")
                    self.enable_ui()
                elif isinstance(msg, (int, float)):
                    self.progress_bar.set(msg / 100)
                    self.status_label.configure(text=f"Status: Mengunduh... {msg:.1f}%")
        except queue.Empty:
            pass
        finally:
            self.after(100, self.process_queue)

    def enable_ui(self):
        """Mengaktifkan kembali tombol dan input setelah proses selesai."""
        self.download_button.configure(state="normal")
        self.link_entry.configure(state="normal")
        self.quality_menu.configure(state="normal")
        self.browse_button.configure(state="normal")

    def open_download_folder(self):
        """Membuka folder penyimpanan yang dipilih."""
        try:
            # Pastikan folder ada sebelum mencoba membukanya
            if not os.path.exists(self.save_path):
                os.makedirs(self.save_path)
                self.status_label.configure(text=f"Status: Folder '{self.save_path}' dibuat.")
            
            self._do_open_folder(self.save_path)

        except Exception as e:
            self.status_label.configure(text=f"Status: Gagal membuka folder. Error: {e}")

    def _do_open_folder(self, path):
        """Fungsi bantuan untuk benar-benar membuka folder."""
        try:
            if sys.platform == "win32":
                os.startfile(path)
            elif sys.platform == "darwin":
                subprocess.run(["open", path])
            else:
                subprocess.run(["xdg-open", path])
        except Exception as e:
            self.status_label.configure(text=f"Status: Gagal membuka folder. Error: {e}")

if __name__ == "__main__":
    # Pastikan shutil diimpor jika digunakan
    import shutil 
    app = DownloaderApp()
    app.mainloop()