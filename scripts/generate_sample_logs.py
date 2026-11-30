import random
from datetime import datetime, timezone, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SAMPLE_DIR = BASE_DIR / "sample_logs"
SAMPLE_DIR.mkdir(parents=True, exist_ok=True)

SIMULATED_HEADER_COMMENT = "# [SIMULATED DATASET] For cybersecurity threat detection training & evaluation only.\n"


def generate_normal_activity_log():
    lines = [SIMULATED_HEADER_COMMENT]
    base_time = datetime(2026, 2, 24, 9, 0, 0, tzinfo=timezone.utc)
    ips = [f"192.168.1.{i}" for i in range(10, 30)]
    users = ["alice", "bob", "charlie", "david", "elena", "frank"]
    resources = ["/index.html", "/dashboard", "/api/v1/profile", "/static/css/style.css", "/static/js/bundle.js", "/products", "/contact"]
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    ]

    curr_time = base_time
    for i in range(120):
        curr_time += timedelta(seconds=random.randint(5, 25))
        ip = random.choice(ips)
        user = random.choice(users) if random.random() > 0.4 else "-"
        method = "GET" if random.random() > 0.15 else "POST"
        res = random.choice(resources)
        status = 200 if random.random() > 0.05 else 304
        size = random.randint(350, 4500)
        agent = random.choice(user_agents)
        time_str = curr_time.strftime("%d/%b/%Y:%H:%M:%S +0000")
        line = f'{ip} - {user} [{time_str}] "{method} {res} HTTP/1.1" {status} {size} "https://company.internal/" "{agent}"\n'
        lines.append(line)

    with open(SAMPLE_DIR / "normal_activity.log", "w", encoding="utf-8") as f:
        f.writelines(lines)


def generate_brute_force_attack_log():
    lines = [SIMULATED_HEADER_COMMENT]
    base_time = datetime(2026, 2, 24, 11, 15, 0, tzinfo=timezone.utc)
    attacker_ip = "192.168.1.188"
    targets = ["admin", "root", "administrator", "manager", "support", "sysadmin"]

    curr_time = base_time
    # 25 failed attempts in 25 seconds
    for i in range(25):
        curr_time += timedelta(seconds=1)
        user = random.choice(targets)
        time_str = curr_time.strftime("%d/%b/%Y:%H:%M:%S +0000")
        line = f'{attacker_ip} - - [{time_str}] "POST /login HTTP/1.1" 401 184 "-" "Hydra/9.5 (Simulated Brute Force Probe)"\n'
        lines.append(line)

    with open(SAMPLE_DIR / "brute_force_attack.log", "w", encoding="utf-8") as f:
        f.writelines(lines)


def generate_suspicious_ip_log():
    lines = [SIMULATED_HEADER_COMMENT]
    base_time = datetime(2026, 2, 24, 13, 0, 0, tzinfo=timezone.utc)
    # Configured blacklisted IPs
    bad_ips = ["198.51.100.45", "203.0.113.88"]
    curr_time = base_time
    for i in range(35):
        curr_time += timedelta(seconds=random.randint(2, 8))
        ip = random.choice(bad_ips)
        res = f"/admin/config_{i}.php"
        time_str = curr_time.strftime("%d/%b/%Y:%H:%M:%S +0000")
        line = f'{ip} - - [{time_str}] "GET {res} HTTP/1.1" 403 210 "-" "ScannerBot/2.1 (Simulated Threat Node)"\n'
        lines.append(line)

    with open(SAMPLE_DIR / "suspicious_ip.log", "w", encoding="utf-8") as f:
        f.writelines(lines)


def generate_unusual_access_log():
    lines = [SIMULATED_HEADER_COMMENT]
    base_time = datetime(2026, 2, 24, 14, 30, 0, tzinfo=timezone.utc)
    flooder_ip = "172.16.50.12"
    curr_time = base_time
    # 120 rapid requests (DoS / Aggressive scraping) + Resource scanning
    for i in range(120):
        curr_time += timedelta(milliseconds=250)
        res = f"/api/v2/item/{i}"
        time_str = curr_time.strftime("%d/%b/%Y:%H:%M:%S +0000")
        line = f'{flooder_ip} - - [{time_str}] "GET {res} HTTP/1.1" 200 850 "-" "Python-urllib/3.12 (Simulated DoS / Scan)"\n'
        lines.append(line)

    with open(SAMPLE_DIR / "unusual_access.log", "w", encoding="utf-8") as f:
        f.writelines(lines)


def generate_mixed_server_logs_csv():
    # 350+ events in structured CSV format
    header = "timestamp,source_ip,username,http_method,requested_resource,status_code,event_type,raw_message\n"
    rows = [header]

    base_time = datetime(2026, 2, 24, 8, 0, 0, tzinfo=timezone.utc)
    curr_time = base_time

    # 1. Normal traffic (200 events)
    for i in range(200):
        curr_time += timedelta(seconds=random.randint(10, 45))
        ip = f"10.0.0.{random.randint(5, 50)}"
        user = f"employee_{random.randint(1, 15)}"
        method = "GET" if random.random() > 0.2 else "POST"
        res = random.choice(["/portal/home", "/api/v1/metrics", "/reports/view", "/documents/download"])
        status = 200
        ev_type = "LOGIN_SUCCESS" if i % 25 == 0 else "HTTP_REQUEST"
        time_str = curr_time.strftime("%Y-%m-%d %H:%M:%S")
        rows.append(f'{time_str},{ip},{user},{method},{res},{status},{ev_type},"Simulated standard corporate employee activity"\n')

    # 2. Brute force burst (10 events)
    bf_time = curr_time + timedelta(minutes=10)
    for i in range(10):
        bf_time += timedelta(seconds=2)
        time_str = bf_time.strftime("%Y-%m-%d %H:%M:%S")
        rows.append(f'{time_str},192.168.1.99,admin,POST,/login,401,LOGIN_FAILED,"Simulated password brute force against admin"\n')

    # 3. Blacklisted IP activity (15 events)
    bad_time = bf_time + timedelta(minutes=5)
    for i in range(15):
        bad_time += timedelta(seconds=3)
        time_str = bad_time.strftime("%Y-%m-%d %H:%M:%S")
        rows.append(f'{bad_time.strftime("%Y-%m-%d %H:%M:%S")},198.51.100.45,-,GET,/wp-login.php,403,ACCESS_DENIED,"Simulated probe from blacklisted scanner"\n')

    # 4. Off-hours access (03:00 AM UTC - 20 events)
    off_time = datetime(2026, 2, 24, 3, 15, 0, tzinfo=timezone.utc)
    for i in range(20):
        off_time += timedelta(seconds=15)
        rows.append(f'{off_time.strftime("%Y-%m-%d %H:%M:%S")},10.200.5.14,night_admin,GET,/backup/database.tar.gz,200,HTTP_REQUEST,"Simulated off-hours database archive download"\n')

    # 5. Machine Learning Anomalous surge (70 events: high error ratio, rapid fire, multiple 401s)
    ml_time = bad_time + timedelta(minutes=15)
    for i in range(70):
        ml_time += timedelta(milliseconds=400)
        rows.append(f'{ml_time.strftime("%Y-%m-%d %H:%M:%S")},10.99.1.55,-,POST,/graphql,500,ACCESS_DENIED,"Simulated automated ML anomalous injection query"\n')

    with open(SAMPLE_DIR / "mixed_server_logs.csv", "w", encoding="utf-8") as f:
        f.writelines(rows)


def generate_all():
    print("[*] Generating simulated sample log files...")
    generate_normal_activity_log()
    generate_brute_force_attack_log()
    generate_suspicious_ip_log()
    generate_unusual_access_log()
    generate_mixed_server_logs_csv()
    print("[+] All 5 sample log files created in sample_logs/ (Total > 500 events).")


if __name__ == "__main__":
    generate_all()
