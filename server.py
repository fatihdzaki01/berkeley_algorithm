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


def request_time(client_ip):
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.settimeout(5)

    try:
        client_socket.connect((client_ip, PORT))
        client_socket.send("TIME_REQUEST".encode())
        client_time = float(client_socket.recv(1024).decode())
        return client_time
    finally:
        client_socket.close()


def send_adjustment(client_ip, adjustment):
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.settimeout(5)

    try:
        client_socket.connect((client_ip, PORT))
        client_socket.send(f"ADJUST {adjustment}".encode())
        response = client_socket.recv(1024).decode()
        return response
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

time_differences = {}

for client in clients:
    try:
        client_time = request_time(client)
        difference = client_time - server_time
        time_differences[client] = difference

        print(f"Client          : {client}")
        print(f"Waktu client    : {client_time}")
        print(f"Selisih waktu   : {difference} detik")
        print()

    except Exception as e:
        print(f"Client {client} tidak bisa dihubungi")
        print(f"Error           : {e}")
        print()

if len(time_differences) == 0:
    print("Tidak ada client yang berhasil dihubungi.")
    raise SystemExit

total_difference = sum(time_differences.values())
average_difference = total_difference / (len(time_differences) + 1)

print("=== HASIL PERHITUNGAN BERKELEY ===")
print(f"Jumlah client aktif     : {len(time_differences)}")
print(f"Rata-rata offset        : {average_difference} detik")
print()

print("=== PENGIRIMAN ADJUSTMENT KE CLIENT ===")

for client, difference in time_differences.items():
    try:
        adjustment = average_difference - difference
        response = send_adjustment(client, adjustment)

        print(f"Client          : {client}")
        print(f"Adjustment      : {adjustment} detik")
        print(f"Response        : {response}")
        print()

    except Exception as e:
        print(f"Gagal mengirim adjustment ke {client}")
        print(f"Error           : {e}")
        print()

print("=== ADJUSTMENT SERVER ===")

try:
    adjust_system_time(average_difference)
    print(f"Jam server diubah sebesar: {average_difference} detik")
except Exception as e:
    print("Gagal mengubah jam server")
    print(f"Error: {e}")

print()
print("Sinkronisasi selesai.")