import socket
import time
import subprocess
import ctypes
import platform
import os

HOST = "0.0.0.0"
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


if not is_admin():
    print("Program client harus dijalankan sebagai Administrator.")
    print("Tutup terminal ini.")
    print("Buka PowerShell atau VS Code dengan Run as Administrator.")
    raise SystemExit


server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server_socket.bind((HOST, PORT))
server_socket.listen(5)

print("=== CLIENT BERKELEY REAL CLOCK ===")
print(f"Listening di port       : {PORT}")
print("Menunggu request dari server...")
print()

while True:
    conn, addr = server_socket.accept()

    try:
        data = conn.recv(1024).decode()

        if data.startswith("SERVER_TIME"):
            server_time = float(data.split()[1])
            local_time = time.time()
            offset = local_time - server_time
            conn.send(f"{local_time} {offset}".encode())

            print(f"Server time diterima    : {addr} -> {server_time}")
            print(f"Waktu lokal client      : {local_time}")
            print(f"Offset dikirim          : {offset} detik")
            print()

        elif data.startswith("ADJUST"):
            adjustment = float(data.split()[1])

            try:
                adjust_system_time(adjustment)
                print(f"Adjustment diterima     : {adjustment} detik")
                print("Jam sistem berhasil diubah")
            except Exception as e:
                print(f"Adjustment diterima     : {adjustment} detik")
                print(f"Gagal mengubah jam      : {e}")

            new_time = time.time()
            conn.send(str(new_time).encode())
            print(f"Waktu sesudah dikirim   : {new_time}")
            print()

    except Exception as e:
        print(f"Error client            : {e}")
        print()

    finally:
        conn.close()