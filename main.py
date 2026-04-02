# ==================================================
# SCRIPT INI DIBUAT OLEH SANO OFFICIAL
# SCRIPT INI BERGUNA SEBAGAI ANTI KILL PANEL
# TELEGRAM: @sanoofc
# ==================================================
# DILARANG MENGHAPUS ATAU RENAME CREATOR ASLI !!
# DILARANG MEMPERJUALBELIKAN SCRIPT INI, APALAGI MEMBAGIKANNYA SECARA GRATIS !!
# ==================================================

import os
import re
import time
import requests
import subprocess
import logging
import psutil
from datetime import datetime, timedelta, timezone

# KONFIGURASI
URL_PTERO = "https://lindacantii.digital-panel.web.id" # pake https:// ya
APIKEY_PTERO = "ptla_VlcI69wzreLUapFFbkBH2tIaH6bwCY73DkGsBHiE60N" # awas ini bukan ptlc🖕🗿🖕
TOKEN_BOT_TELE = "8422379050:AAFYcbhrL-ZRlBvvX5gK-KnY2t6KtkPuoBE" # dari @BotFather
ID_CHAT_TELE_UNTUK_NOTIF = "-1003576927826" # jika id grup/channel, jgn lupa harus diberi awalan -100 (kalo belum ada -100nya)
ID_SERVER_TIDAK_PERLU_DICEK = [1] # ID Server yg tidak akan di-cek, sebaiknya isi hanya id server milikmu saja

# --- LIMIT DISK ---
JEDA_CEK_DETIK = 5 # cek setiap 5 detik
BATAS_LONJAKAN_GB = 2.0 # limit lonjakan disk dalam GB setelah JEDA_CEK_DETIK
MAKSIMAL_UKURAN_GB = 6.0 # maksimal ukuran disk sebuah server

# --- LIMIT PROCESS ---
BATAS_RAM_PROSES_GB = 2.0 # jika lebih dari ini, langsung suspend
BATAS_PERINGATAN = 5 # untuk peringatan skrip ilegal biasa
BATAS_STRIKE_CPU = 6 # 6 x 5 detik = 30 detik masa toleransi khusus CPU

NAMA_PROSES_JAHAT_UMUM = [
    # --- EXISTING: DDoS & Stresser ---
    'flood', 'ddos', 'attack', 'stress', 'stresser', 'booter',
    'udp', 'tcp', 'handshake', 'syn', 'ack', 'bypass',
    'hoic', 'loic', 'slowloris', 'hulk', 'goldeneye', 'zombie', 'botnet',
    'method', 'mix', 'socket', 'proxy',
    # --- EXISTING: Crypto Mining ---
    'xmrig', 'minerd', 'cpuminer', 'ethminer', 'stratum', 'hashrate',
    'coin', 'wallet',
    # --- EXISTING: Malicious ---
    'payload', 'backdoor', 'shell', 'reverse', 'pwn', 'hack',
    'kill', 'bomb', 'destroy',
    # Variasi Flooder & Spammer
    'flooder', 'flooder1', 'flooder2', 'floodb', 'floods',
    # Method HTTP/2, HTTP/3 & TLS Bypass
    'h2-aal', 'h2-blast', 'h2-bypass', 'h2-fast', 'h2-flash', 'h2-flood',
    'h2-hold', 'h2-meris', 'h2-vryz', 'h2ca', 'h2cf', 'h2f', 'h2f3', 'h2xc',
    'h3-flood', 'h3-wyn', 'http-custom', 'http-flood', 'http-raw', 'http2-fast',
    'https-flood', 'tlsx', 'tlsx2', 'tlsv2',
    # Nama Method Spesifik (Sering dipakai di komunitas)
    'flutra', 'flutrav', 'glory', 'h1f3', 'torigin', 'xcbypas', 'cibi', 
    'meris', 'vryz', 'wyn', 'mouser', 'quantum', 'tayo', 'uz', 'xpriv', 
    'xsn', 'xyn', 'yaya', 'browx', 'bom',
    # Bypass Keamanan Web (UAM, Cloudflare, Captcha)
    'uam', 'uam_bypass', 'turnstile-solver', 'recaptcha-solver', 
    'captcha-text-solver', 'turnstile',
    # Protocol / Service Killer Spesifik
    'ssh-kill', 'tcp-pps', 'udp-hex', 'udps', 'xcddos', 'xcudp', 'zero-rst',
    # Botnet Package, Cache Tools, & Nama Aneh Lainnya
    'alyasam', 'lovenet', 'lovenet-space', 'lovenet-steven', 'killnet',
    'rapid-good', 'storm', 'strike', 'thunder', 'rape', 'hold', 'vhold',
    'starsxmc', 'starsxssh', 'starsxsamp', 'starsxwifi'
]

# Ekstensi file yg tidak akan dihapus
EKSTENSI_AMAN = ['.jar', '.zip', '.tar.gz']


# ==================================================
# MULAI DARI SINI JANGAN ADA YG DIUBAH, KECUALI KALO LU PAHAM CODING + ALURNYA
# ==================================================
FOLDER_PANTAU = "/var/lib/pterodactyl/volumes"

def konversi_waktu_wib(*args):
    waktu_utc_sekarang = datetime.now(timezone.utc)
    return (waktu_utc_sekarang + timedelta(hours=7)).timetuple()

logging.Formatter.converter = konversi_waktu_wib
logging.basicConfig(
    format='[%(asctime)s] %(message)s',
    level=logging.INFO,
    datefmt='%H:%M:%S'
)

header_api = {
    "Authorization": f"Bearer {APIKEY_PTERO}",
    "Content-Type": "application/json",
    "Accept": "application/json"
}

cache_ukuran_server = {}
cache_server_penuh = set()
cache_io_proses = {}
cache_peringatan_server = {}

def bersihkan_teks_md(teks):
    if not teks: return ""
    return re.sub(r'([_*\[\]()~`>#+\-=|{}.!])', r'\\\1', str(teks))

def kirim_notif_tele(pesan_teks):
    try:
        url_tele = f"https://api.telegram.org/bot{TOKEN_BOT_TELE}/sendMessage"
        payload_data = {"chat_id": ID_CHAT_TELE_UNTUK_NOTIF, "text": pesan_teks, "parse_mode": "MarkdownV2", "disable_web_page_preview": True}
        requests.post(url_tele, json=payload_data, timeout=5)
    except Exception as error_tele:
        logging.error(f"Gagal kirim telegram: {error_tele}")

def ambil_info_server(uuid_server):
    try:
        url_target = f"{URL_PTERO}/api/application/servers?filter[uuid]={uuid_server}"
        respon_server = requests.get(url_target, headers=header_api, timeout=1.5) 

        if respon_server.status_code != 200:
            logging.error(f"⚠️ Panel API Error {respon_server.status_code}: Disk mungkin 100% penuh!")
            return None

        data_json = respon_server.json()['data']
        if len(data_json) == 0: return None
        
        atribut_server = data_json[0]['attributes']
        id_pemilik = atribut_server['user']

        url_user = f"{URL_PTERO}/api/application/users/{id_pemilik}"
        respon_user = requests.get(url_user, headers=header_api, timeout=1.5)
        atribut_user = respon_user.json()['attributes']
        
        return {
            "id_server": atribut_server['id'], 
            "nama_server": atribut_server['name'],
            "uuid_server": atribut_server['uuid'],
            "nama_pemilik": f"{atribut_user['first_name']} {atribut_user['last_name']}",
            "username_pemilik": atribut_user['username'],
            "email_pemilik": atribut_user['email'],
            "id_owner": atribut_user['id']
        }
    except Exception as e: 
        logging.error(f"Gagal mengambil data API: {e}")
        return None

def suspend_server(id_internal):
    try:
        url_suspend = f"{URL_PTERO}/api/application/servers/{id_internal}/suspend"
        respon_suspend = requests.post(url_suspend, headers=header_api)
        return respon_suspend.status_code == 204
    except: return False

def kill_proses(pid_target):
    try:
        proses_target = psutil.Process(pid_target)
        proses_target.kill()
        return True
    except: return False

def cek_ukuran_folder_gb(jalur_folder):
    try:
        hasil_cek = subprocess.check_output(['du', '-sk', jalur_folder], stderr=subprocess.DEVNULL)
        return int(hasil_cek.split()[0].decode('utf-8')) / 1024 / 1024 
    except: return 0

def bersihkan_sampah_docker(uuid_server):
    if not uuid_server: return
    try:
        perintah_hapus = "rm -rf /tmp/* /tmp/.* /dev/shm/* /dev/shm/.* /var/tmp/* /var/tmp/.* /run/.lock 2>/dev/null"
        subprocess.run(['docker', 'exec', uuid_server, 'sh', '-c', perintah_hapus], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        logging.info(f"🧹 Docker Internal Cache Cleaned for UUID: {uuid_server}")
    except Exception as e:
        pass

def bersih_bersih_otomatis(jalur_folder):
    total_mb_dihapus = 0
    jumlah_file_dihapus = 0
    KATA_KUNCI_FILE_JAHAT = ['payload', 'kill', 'disk-bomb', 'crash-server', 'flood', 'ddos', 'blast', 'trash', 'farizgd']
    BATAS_UKURAN_AGRESIF_MB = 110.0
    BATAS_AKUMULASI_EKSTENSI_MB = 1024.0
    BATAS_JUMLAH_FILE_EKSTENSI = 10000
    FOLDER_KEBAL_AKUMULASI = ['node_modules', '.npm']

    akumulasi_ekstensi = {}

    for root_dir, list_dir, list_file in os.walk(jalur_folder):
        di_dalam_folder_kebal = any(kebal in root_dir.split(os.sep) for kebal in FOLDER_KEBAL_AKUMULASI)

        for nama_file in list_file:
            jalur_lengkap_file = os.path.join(root_dir, nama_file)
            try:
                ukuran_file_mb = os.path.getsize(jalur_lengkap_file) / (1024 * 1024)
                _, ekstensi = os.path.splitext(nama_file)
                ekstensi = ekstensi.lower()
                if not ekstensi: ekstensi = "TANPA_EKSTENSI"

                ekstensi_aman = any(nama_file.endswith(ext) for ext in EKSTENSI_AMAN)
                nama_kecil_file = nama_file.lower()
                ada_kata_jahat = any(kata in nama_kecil_file for kata in KATA_KUNCI_FILE_JAHAT)
                
                harus_dihapus = False
                
                if ada_kata_jahat:
                    harus_dihapus = True
                elif not ekstensi_aman and ukuran_file_mb > BATAS_UKURAN_AGRESIF_MB:
                    harus_dihapus = True

                if harus_dihapus:
                    try:
                        subprocess.run(['chattr', '-i', jalur_lengkap_file], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        os.remove(jalur_lengkap_file)
                        total_mb_dihapus += ukuran_file_mb
                        jumlah_file_dihapus += 1
                    except Exception as e:
                        logging.warning(f"Gagal menghapus file {jalur_lengkap_file}: {e}")
                else:
                    if not ekstensi_aman and not di_dalam_folder_kebal:
                        if ekstensi not in akumulasi_ekstensi:
                            akumulasi_ekstensi[ekstensi] = {'total_mb': 0, 'jumlah_file': 0, 'files': []}
                        akumulasi_ekstensi[ekstensi]['total_mb'] += ukuran_file_mb
                        akumulasi_ekstensi[ekstensi]['jumlah_file'] += 1
                        akumulasi_ekstensi[ekstensi]['files'].append(jalur_lengkap_file)
            except Exception:
                pass

    for ekstensi, data in akumulasi_ekstensi.items():
        if data['total_mb'] > BATAS_AKUMULASI_EKSTENSI_MB or data['jumlah_file'] > BATAS_JUMLAH_FILE_EKSTENSI:
            logging.warning(f"🧹 Mass-Clean Triggered! Ekstensi '{ekstensi}' mencapai {data['total_mb']:.2f}MB / {data['jumlah_file']} File")
            for path_file in data['files']:
                try:
                    subprocess.run(['chattr', '-i', path_file], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    os.remove(path_file)
                    jumlah_file_dihapus += 1
                except Exception as e:
                    logging.warning(f"Gagal menghapus file {path_file}: {e}")
            total_mb_dihapus += data['total_mb']

    return total_mb_dihapus, jumlah_file_dihapus

def rakit_pesan_laporan(tipe_alert, data_detail, alasan_tindakan, info_pemilik=None):
    if info_pemilik:
        nama_owner = bersihkan_teks_md(info_pemilik['nama_pemilik'])
        user_owner = bersihkan_teks_md(info_pemilik['username_pemilik'])
        id_owner = bersihkan_teks_md(str(info_pemilik['id_owner']))
        email_owner = bersihkan_teks_md(info_pemilik['email_pemilik'])
        nama_srv = bersihkan_teks_md(info_pemilik['nama_server'])
        uuid_srv = bersihkan_teks_md(info_pemilik['uuid_server'].split('-')[0])
        id_srv = bersihkan_teks_md(str(info_pemilik['id_server']))

        bagian_user = (
            f"👤 *DATA OWNER:*\n"
            f"> 📛 {nama_owner} \\(`{user_owner}`\\)\n"
            f"> 📧 Email: `{email_owner}`\n"
            f"> 🆔 User ID: `{id_owner}`\n\n"
            f"📦 *DATA SERVER:*\n"
            f"> 🏷️ {nama_srv}\n"
            f"> 🆔 UUID: `{uuid_srv}` \\(ID: `{id_srv}`\\)\n"
        )
    else:
        bagian_user = "👤 *DATA OWNER:* _Tidak Terdeteksi_\n\n"

    pesan_final = (
        f"🛡️ *PANEL GUARD ACTION* 🛡️\n"
        f"🚨 *Tipe: {tipe_alert}*\n\n"
        f"{bagian_user}"
        f"📊 *Detail Pelanggaran & Pembersihan:*\n{data_detail}\n\n"
        f"🛑 *Hukuman:* {bersihkan_teks_md(alasan_tindakan)}\n\n"
        f"📢 *INFO USER:*\n"
        f"_Jika ini kesalahan sistem \\(salah tangkap\\), silakan lapor ke Admin agar diperbaiki\\._"
    )
    return pesan_final

def pantau_proses_nakal():
    waktu_sekarang = time.time()
    pid_aktif_sekarang = set()
    pengumpulan_data = {}

    for proses in psutil.process_iter(['pid', 'name', 'cmdline', 'memory_info', 'uids']):
        try:
            if proses.info.get('uids'):
                uid_nyata = proses.info['uids'].real
                if uid_nyata < 500: continue

            pid_aktif = proses.info['pid']
            pid_aktif_sekarang.add(pid_aktif)
            baris_perintah = proses.info['cmdline']
            if not baris_perintah: continue

            perintah_asli = " ".join(baris_perintah)
            perintah_lengkap = perintah_asli.lower()
            
            perintah_aman = [
                'npm i ', 'npm install ', 'yarn add ', 'pip install ', 'pip3 install ', 'apt install ',
                'ffmpeg ', 'ffprobe ', 'node-gyp', 'build/release', 'binding.gyp',
                '/entrypoint.sh', 'bash /entrypoint.sh', 'ash /entrypoint.sh', './entrypoint.sh',
                'java -jar', 'java -xms', 'java -xmx', 'bedrock_server', 'srcds_run'
            ]
            if any(cmd_aman in perintah_lengkap for cmd_aman in perintah_aman): continue

            uuid_terdeteksi = None
            try:
                env_proses = proses.environ()
                if 'P_SERVER_UUID' in env_proses:
                    uuid_terdeteksi = env_proses['P_SERVER_UUID']
            except: pass

            if not uuid_terdeteksi: continue

            io_kounter = proses.io_counters()
            write_sekarang = io_kounter.write_bytes
            write_chars_sekarang = io_kounter.write_chars

            kecepatan_mb_s = 0.0
            kecepatan_chars_mb_s = 0.0

            if pid_aktif in cache_io_proses:
                data_cache = cache_io_proses[pid_aktif]
                waktu_lalu = data_cache[0]
                write_lalu = data_cache[1]
                chars_lalu = data_cache[2]
                
                selisih_waktu = waktu_sekarang - waktu_lalu
                if selisih_waktu > 0:
                    kecepatan_mb_s = ((write_sekarang - write_lalu) / 1024 / 1024) / selisih_waktu
                    kecepatan_chars_mb_s = ((write_chars_sekarang - chars_lalu) / 1024 / 1024) / selisih_waktu
            
            cache_io_proses[pid_aktif] = (waktu_sekarang, write_sekarang, write_chars_sekarang)
            terdeteksi_nama_jahat = any(re.search(rf'\b{kata}\b', perintah_lengkap) for kata in NAMA_PROSES_JAHAT_UMUM)
            terdeteksi_algoritma = bool(re.search(r'\bnode\b\s+.*?\.js\s+(?:https?://\S+|\d{1,3}(?:\.\d{1,3}){3})\s+\d+', perintah_lengkap))
            terdeteksi_node_abuse = bool(re.search(r'--expose-gc|--max-old-space-size=(?:819[2-9]|\d{5,})', perintah_lengkap))
            terdeteksi_io = kecepatan_mb_s > 800.0
            terdeteksi_log = kecepatan_chars_mb_s > 800.0

            terdeteksi_network = False
            jumlah_koneksi = 0
            jumlah_fd = 0
            
            try: jumlah_koneksi = len(proses.connections(kind='all'))
            except: pass

            try: jumlah_fd = proses.num_fds()
            except: pass

            if jumlah_koneksi > 30 or jumlah_fd > 60: 
                terdeteksi_network = True

            if uuid_terdeteksi not in pengumpulan_data:
                pengumpulan_data[uuid_terdeteksi] = {
                    'pelanggaran_mutlak': [],
                    'pids': [],
                    'cmd_sampel': perintah_asli,
                    'ram_docker': 0.0,
                    'cpu_docker': 0.0
                }

            pengumpulan_data[uuid_terdeteksi]['pids'].append(pid_aktif)
            pelanggaran_ditemukan = False

            if terdeteksi_nama_jahat: 
                pengumpulan_data[uuid_terdeteksi]['pelanggaran_mutlak'].append("Illegal Script")
                pelanggaran_ditemukan = True
            if terdeteksi_algoritma: 
                pengumpulan_data[uuid_terdeteksi]['pelanggaran_mutlak'].append("DDoS Algorithm")
                pelanggaran_ditemukan = True
            if terdeteksi_node_abuse: 
                pengumpulan_data[uuid_terdeteksi]['pelanggaran_mutlak'].append("Node.js V8 Engine Abuse")
                pelanggaran_ditemukan = True
            if terdeteksi_io: 
                pengumpulan_data[uuid_terdeteksi]['pelanggaran_mutlak'].append("Disk Write Abuse")
                pelanggaran_ditemukan = True
            if terdeteksi_log: 
                pengumpulan_data[uuid_terdeteksi]['pelanggaran_mutlak'].append("Log Bombing / Console Spam")
                pelanggaran_ditemukan = True
            if terdeteksi_network: 
                pengumpulan_data[uuid_terdeteksi]['pelanggaran_mutlak'].append("Network Spam / Local DDoS")
                pelanggaran_ditemukan = True

            if pelanggaran_ditemukan:
                pengumpulan_data[uuid_terdeteksi]['cmd_sampel'] = perintah_asli

        except: pass

    try:
        hasil_docker = subprocess.check_output(
            ['docker', 'stats', '--no-stream', '--format', '{{.Name}}|{{.CPUPerc}}|{{.MemUsage}}'], 
            stderr=subprocess.DEVNULL
        ).decode('utf-8').strip().split('\n')

        for baris in hasil_docker:
            if '|' in baris and len(baris.split('|')[0].strip()) == 36:
                bagian = baris.split('|')
                uuid = bagian[0].strip()
                
                if uuid in pengumpulan_data:
                    cpu_str = bagian[1].replace('%', '').strip()
                    mem_raw = bagian[2].split('/')[0].strip().lower()

                    mem_gb = 0.0
                    if 'gib' in mem_raw:
                        mem_gb = float(mem_raw.replace('gib', '').strip())
                    elif 'mib' in mem_raw:
                        mem_gb = float(mem_raw.replace('mib', '').strip()) / 1024.0

                    try:
                        cpu_float = float(cpu_str)
                    except: cpu_float = 0.0

                    pengumpulan_data[uuid]['ram_docker'] = mem_gb
                    pengumpulan_data[uuid]['cpu_docker'] = cpu_float

                    if mem_gb > BATAS_RAM_PROSES_GB:
                        pengumpulan_data[uuid]['pelanggaran_mutlak'].append(f"RAM Abuse / Cluster Bomb ({mem_gb:.2f} GB)")

                    if cpu_float > 300.0:
                        strike_cpu = cache_peringatan_server.get(uuid + "_cpu", 0) + 1
                        cache_peringatan_server[uuid + "_cpu"] = strike_cpu
                        
                        if strike_cpu >= BATAS_STRIKE_CPU:
                            pengumpulan_data[uuid]['pelanggaran_mutlak'].append(f"CPU Spinloop / Multi-Core Abuse ({cpu_float:.2f}%)")
                    
                    elif cpu_float >= 85.0:
                        strike_lambat = cache_peringatan_server.get(uuid + "_cpu_slow", 0) + 1
                        cache_peringatan_server[uuid + "_cpu_slow"] = strike_lambat
                        
                        if strike_lambat >= 36: # 3 menit
                            pengumpulan_data[uuid]['pelanggaran_mutlak'].append(f"Sustained Single-Core Abuse ({cpu_float:.2f}%)")
                    else:
                        strike_lama = cache_peringatan_server.get(uuid + "_cpu", 0)
                        if strike_lama > 0:
                            cache_peringatan_server[uuid + "_cpu"] = max(0, strike_lama - 2)
                            
                        strike_lambat_lama = cache_peringatan_server.get(uuid + "_cpu_slow", 0)
                        if strike_lambat_lama > 0:
                            cache_peringatan_server[uuid + "_cpu_slow"] = max(0, strike_lambat_lama - 5) 

    except Exception as e: 
        logging.error(f"Error Docker Stats: {e}")

    for uuid, data in pengumpulan_data.items():
        if not data['pelanggaran_mutlak']: continue

        alasan_hukuman = data['pelanggaran_mutlak'][0]
        harus_suspend_langsung = False
        kata_kunci_mati = [
            "Disk Write Abuse",
            "Log Bombing",
            "V8 Engine Abuse",
            "CPU Spinloop",
            "Sustained Single-Core"
        ]
        
        if any(keyword in alasan_hukuman for keyword in kata_kunci_mati):
            harus_suspend_langsung = True

        info_klien = ambil_info_server(uuid)
        logging.warning(f"🔪 KILL CLUSTER {uuid} | RAM: {data['ram_docker']:.2f}GB | CPU: {data['cpu_docker']:.2f}% | Trigger: {alasan_hukuman}")
        
        mb_dihapus = 0.0
        jumlah_file = 0

        if harus_suspend_langsung:
            hukuman_tindakan = "Kill, Destroy Docker & Suspend API"
            logging.warning(f"☠️ FORCE KILL DOCKER CONTAINER: {uuid}")
            pesan_instant_kill = f"\\033[1;41m\\033[1;37m [SANO GUARD] \\033[0m \\033[1;31m Wkwk ada hama nih, lagi ngapain bang? 😹😹😹\\033[0m"
            subprocess.run(['docker', 'exec', uuid, 'sh', '-c', f'echo -e "{pesan_instant_kill}" > /proc/1/fd/1'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["docker", "kill", uuid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if info_klien: suspend_server(info_klien['id_server'])
        else:
            peringatan_ke = cache_peringatan_server.get(uuid, 0) + 1
            cache_peringatan_server[uuid] = peringatan_ke
            
            if peringatan_ke >= BATAS_PERINGATAN:
                hukuman_tindakan = "Kill, Destroy Docker & Suspend API"
                alasan_hukuman = f"Batas Peringatan Tercapai ({peringatan_ke}/{BATAS_PERINGATAN}) - {alasan_hukuman}"
                pesan_console = f"\\033[1;41m\\033[1;37m [SANO GUARD] BANNED {peringatan_ke}/{BATAS_PERINGATAN} \\033[0m \\033[1;31mBatas peringatan maksimal tercapai! Server disuspend permanen.\\033[0m"
                subprocess.run(['docker', 'exec', uuid, 'sh', '-c', f'echo -e "{pesan_console}" > /proc/1/fd/1'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["docker", "kill", uuid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if info_klien: suspend_server(info_klien['id_server'])
            else:
                hukuman_tindakan = f"Warning {peringatan_ke}/{BATAS_PERINGATAN} (Proses Dihentikan Paksa)"
                pesan_console = f"\\033[1;41m\\033[1;37m [SANO GUARD] WARNING {peringatan_ke}/{BATAS_PERINGATAN} \\033[0m \\033[1;33mTerdeteksi {alasan_hukuman}! Server akan disuspend jika diulangi.\\033[0m"
                subprocess.run(['docker', 'exec', uuid, 'sh', '-c', f'echo -e "{pesan_console}" > /proc/1/fd/1'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                for p in data['pids']: kill_proses(p)

        bersihkan_sampah_docker(uuid)
        jalur_volume = os.path.join(FOLDER_PANTAU, uuid)
        if os.path.exists(jalur_volume):
            mb_dihapus, jumlah_file = bersih_bersih_otomatis(jalur_volume)

        cmd_bersih = data['cmd_sampel'].replace('/home/container/', '').replace('/home/container', '')
        cmd_bersih = re.sub(r'/usr/(?:local/)?bin/', '', cmd_bersih)
        cmd_bersih = re.sub(r'(?:/bin/|/usr/bin/)?\b(?:sh|bash)\b\s+-c\s+', '', cmd_bersih)
        cmd_bersih = re.sub(r'(?:/bin/|/usr/bin/)\b(sh|bash)\b', r'\1', cmd_bersih)
        cmd_bersih = re.sub(r'\s+', ' ', cmd_bersih).strip()
        
        teks_cmd = bersihkan_teks_md(cmd_bersih)
        teks_ram = bersihkan_teks_md(f"{data['ram_docker']:.2f}")
        teks_cpu = bersihkan_teks_md(f"{data['cpu_docker']:.2f}")
        teks_dihapus = bersihkan_teks_md(f"{mb_dihapus:.2f}")
        teks_file = bersihkan_teks_md(str(jumlah_file))

        detail_laporan = (
            f"> 💻 CMD: `{teks_cmd}`\n"
            f"> 🧠 RAM Eksekusi: `{teks_ram} GB`\n"
            f"> ⚙️ CPU Eksekusi: `{teks_cpu}%`\n"
            f"> ⚡ Trigger: `{bersihkan_teks_md(alasan_hukuman)}`\n\n"
            f"🧹 *Hasil Pembersihan Otomatis:*\n"
            f"> 🗂️ Volume Clean: `{teks_dihapus} MB` \\(`{teks_file}` File\\)\n"
            f"> 🗑️ Docker Cache: `Force Purged`"
        )
        kirim_notif_tele(rakit_pesan_laporan("ILLEGAL PROCESS", detail_laporan, hukuman_tindakan, info_klien))

    pid_kadaluarsa = set(cache_io_proses.keys()) - pid_aktif_sekarang
    for pid in pid_kadaluarsa:
        del cache_io_proses[pid]

def main():
    logging.info(f"🛡️ Panel Guard Started.")
    while True:
        try:
            if os.path.exists(FOLDER_PANTAU):
                for nama_folder in os.listdir(FOLDER_PANTAU):
                    full_path_folder = os.path.join(FOLDER_PANTAU, nama_folder)
                    if os.path.isdir(full_path_folder) and len(nama_folder) == 36:
                        ukuran_saat_ini = cek_ukuran_folder_gb(full_path_folder)
                        ukuran_sebelum = cache_ukuran_server.get(nama_folder, ukuran_saat_ini)
                        lonjakan_gb = ukuran_saat_ini - ukuran_sebelum
                        cache_ukuran_server[nama_folder] = ukuran_saat_ini
                        
                        lewat_batas_maksimal = ukuran_saat_ini > MAKSIMAL_UKURAN_GB
                        lonjakan_tidak_wajar = lonjakan_gb > BATAS_LONJAKAN_GB
                        
                        harus_eksekusi = False
                        
                        if lonjakan_tidak_wajar:
                            harus_eksekusi = True
                        elif lewat_batas_maksimal and nama_folder not in cache_server_penuh:
                            harus_eksekusi = True
                            
                        if lewat_batas_maksimal:
                            cache_server_penuh.add(nama_folder)
                        elif nama_folder in cache_server_penuh:
                            cache_server_penuh.remove(nama_folder)

                        if harus_eksekusi:
                            info_klien = ambil_info_server(nama_folder)
                            if info_klien and info_klien['id_server'] in ID_SERVER_TIDAK_PERLU_DICEK: continue

                            alasan_eksekusi = "Suspend (Lonjakan Disk Tidak Wajar)" if lonjakan_tidak_wajar else "Suspend (Max Size Limit)"
                            suspend_berhasil = False
                            pesan_disk = f"\\033[1;41m\\033[1;37m [SANO GUARD] \\033[0m \\033[1;31m Waduh ada hama sok²an kill panel nih😹😹😹\\033[0m"
                            subprocess.run(['docker', 'exec', nama_folder, 'sh', '-c', f'echo -e "{pesan_disk}" > /proc/1/fd/1'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

                            if info_klien:
                                logging.warning(f"⛔ Mencoba Suspend Server ID {info_klien['id_server']} via API...")
                                suspend_berhasil = suspend_server(info_klien['id_server'])
                            
                            if not suspend_berhasil:
                                logging.warning(f"⚠️ API Panel Error/Mati! Eksekusi Docker Kill paksa untuk UUID: {nama_folder} agar disk tidak makin penuh.")
                                subprocess.run(["docker", "kill", nama_folder], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                                if not info_klien:
                                    alasan_eksekusi += " + Force Kill Process"

                            mb_dihapus, jumlah_file = bersih_bersih_otomatis(full_path_folder)
                            bersihkan_sampah_docker(nama_folder)
                            
                            if not suspend_berhasil:
                                logging.info("⏳ Disk telah dibersihkan awal. Menunggu API Panel pulih kembali (2 detik)...")
                                time.sleep(2)
                                
                                if not info_klien:
                                    info_klien = ambil_info_server(nama_folder)
                                
                                if info_klien:
                                    logging.warning(f"🔒 Mengunci Suspend Server ID {info_klien['id_server']} setelah API pulih...")
                                    suspend_berhasil = suspend_server(info_klien['id_server'])
                                    if suspend_berhasil:
                                        logging.info("✅ Suspend Susulan BERHASIL!")
                                    else:
                                        logging.error("❌ API tetap gagal merespons Suspend setelah disk lega.")
                                        alasan_eksekusi += " (API Gagal Merespons)"

                                subprocess.run(["docker", "kill", nama_folder], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                                mb_tambahan, file_tambahan = bersih_bersih_otomatis(full_path_folder)
                                bersihkan_sampah_docker(nama_folder)

                                mb_dihapus += mb_tambahan
                                jumlah_file += file_tambahan

                            teks_ukuran = bersihkan_teks_md(f"{ukuran_saat_ini:.2f}")
                            teks_lonjakan = bersihkan_teks_md(f"{lonjakan_gb:.2f}")
                            teks_dihapus = bersihkan_teks_md(f"{mb_dihapus:.2f}")
                            teks_file = bersihkan_teks_md(str(jumlah_file))

                            detail_laporan = (
                                f"> 💽 Size Now: `{teks_ukuran} GB` \\(\\+`{teks_lonjakan} GB`\\)\n\n"
                                f"🧹 *Hasil Pembersihan Otomatis:*\n"
                                f"> 🗂️ Volume Clean: `{teks_dihapus} MB` \\(`{teks_file}` File\\)\n"
                                f"> 🗑️ Docker Cache: `Force Purged`"
                            )
                            
                            label_srv = info_klien['nama_server'] if info_klien else nama_folder
                            label_owner = info_klien['username_pemilik'] if info_klien else "Unknown"
                            logging.warning(f"🚨 DISK VIOLATION | Server: {label_srv} ({label_owner}) | Size: {ukuran_saat_ini:.2f}GB | Action: Suspend & Cleaned")
                            kirim_notif_tele(rakit_pesan_laporan("DISK VIOLATION", detail_laporan, alasan_eksekusi, info_klien))

            pantau_proses_nakal()
            time.sleep(JEDA_CEK_DETIK)

        except KeyboardInterrupt: break
        except Exception as error_loop:
            logging.error(f"Error Loop: {error_loop}")
            time.sleep(5)

if __name__ == "__main__":
    main()
