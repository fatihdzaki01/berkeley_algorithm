import socket
import time
import subprocess
import ctypes
import platform
import os

clients = [
    "100.78.76.73",
    "100.99.218.78",
    "100.89.60.29",
    "100.78.200.58",
    "100.85.127.99",
    "100.91.167.58",
    "100.84.207.13"
]

PORT = 5000


def is_admin():
    system = platform.system()

    if system == "Windows":
        try:
            return ctypes.windll.shell32.IsUserAnAdmin()
        except Exception:
            return False

    if system in ["Linux", "Darwin"]:
        try:
            return os.geteuid() == 0
        except Exception:
            return False

    return False


def get_powershell_path():
    candidates = [
        r"C:\Windows\Sysnative\WindowsPowerShell\v1.0\powershell.exe",
        r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
        "powershell.exe",
    ]

    for path in candidates:
        if os.path.exists(path) or path == "powershell.exe":
            return path

    raise FileNotFoundError("PowerShell tidak ditemukan")


def run_command(command):
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        error_message = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(error_message)


def adjust_system_time(adjustment):
    system = platform.system()

    if system == "Windows":
        powershell = get_powershell_path()
        command = f"$newTime = (Get-Date).AddSeconds({adjustment}); Set-Date -Date $newTime"

        run_command([
            powershell,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            command,
        ])

    else:
        raise RuntimeError("Perubahan jam otomatis hanya disiapkan untuk Windows")


def request_offset(client_ip, server_time):
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.settimeout(5)

    try:
        client_socket.connect((client_ip, PORT))
        client_socket.send(f"SERVER_TIME {server_time}".encode())
        data = client_socket.recv(1024).decode().split()
        local_time = float(data[0])
        offset = float(data[1])
        return local_time, offset
    finally:
        client_socket.close()


def send_adjustment(client_ip, adjustment):
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.settimeout(5)

    try:
        client_socket.connect((client_ip, PORT))
        client_socket.send(f"ADJUST {adjustment}".encode())
        post_time = float(client_socket.recv(1024).decode())
        return post_time
    finally:
        client_socket.close()


if not is_admin():
    print("Program server harus dijalankan sebagai Administrator.")
    print("Tutup terminal ini.")
    print("Buka PowerShell atau VS Code dengan Run as Administrator.")
    raise SystemExit


server_time = time.time()

print("=== SERVER BERKELEY REAL CLOCK ===")
print("Nama server     : rambatungu25")
print("IP server       : 100.87.168.12")
print(f"Waktu server    : {server_time}")
print()

pre_times = {}
offsets = {}

for client in clients:
    try:
        local_time, offset = request_offset(client, server_time)
        pre_times[client] = local_time
        offsets[client] = offset

        print(f"Client          : {client}")
        print(f"Waktu sebelum   : {local_time}")
        print(f"Offset          : {offset} detik")
        print()

    except Exception as e:
        print(f"Client {client} tidak bisa dihubungi")
        print(f"Error           : {e}")
        print()

if len(offsets) == 0:
    print("Tidak ada client yang berhasil dihubungi.")
    raise SystemExit

total_offset = sum(offsets.values())
average_offset = total_offset / (len(offsets) + 1)

print("=== HASIL PERHITUNGAN BERKELEY ===")
print(f"Jumlah client aktif     : {len(offsets)}")
print(f"Rata-rata offset        : {average_offset} detik")
print()

print("=== PENGIRIMAN ADJUSTMENT KE CLIENT ===")

post_times = {}

for client, offset in offsets.items():
    try:
        adjustment = average_offset - offset
        post_time = send_adjustment(client, adjustment)
        post_times[client] = post_time

        print(f"Client          : {client}")
        print(f"Adjustment      : {adjustment} detik")
        print(f"Waktu sesudah   : {post_time}")
        print()

    except Exception as e:
        print(f"Gagal mengirim adjustment ke {client}")
        print(f"Error           : {e}")
        print()

print("=== ADJUSTMENT SERVER ===")

try:
    adjust_system_time(average_offset)
    print(f"Jam server diubah sebesar: {average_offset} detik")
except Exception as e:
    print("Gagal mengubah jam server")
    print(f"Error: {e}")

server_post_time = time.time()

print()
print("=" * 90)
print(f"| {'Node':<15} | {'Waktu Sebelum':<20} | {'Offset':<10} | {'Waktu Sesudah':<20} | {'Selisih Akhir':<15} |")
print("=" * 90)
print(f"| {'Server':<15} | {server_time:<20.6f} | {0:<10.6f} | {server_post_time:<20.6f} | {0:<15.6f} |")

for client in offsets:
    selisih = post_times.get(client, 0) - server_post_time
    print(f"| {client:<15} | {pre_times[client]:<20.6f} | {offsets[client]:<10.6f} | {post_times.get(client, 0):<20.6f} | {selisih:<15.6f} |")

print("=" * 90)
print()
print("Sinkronisasi selesai.")