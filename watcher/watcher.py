# import os
# import subprocess
# import time
# import json
# import requests
# from collections import deque

# # -----------------------------
# # Configuration
# # -----------------------------
# LOG_FILE = "/var/log/nginx/access.log"
# SLACK_WEBHOOK = os.environ.get("SLACK_WEBHOOK_URL")
# ERROR_RATE_THRESHOLD = float(os.environ.get("ERROR_RATE_THRESHOLD", 2))
# WINDOW_SIZE = int(os.environ.get("WINDOW_SIZE", 200))
# ALERT_COOLDOWN_SEC = int(os.environ.get("ALERT_COOLDOWN_SEC", 300))
# MAINTENANCE_MODE = os.environ.get("MAINTENANCE_MODE", "0") == "1"

# last_pool = None
# last_alert_time = 0
# error_window = deque(maxlen=WINDOW_SIZE)

# # -----------------------------
# # Slack alert function
# # -----------------------------
# def send_slack_alert(message):
#     global last_alert_time
#     now = time.time()
#     if now - last_alert_time < ALERT_COOLDOWN_SEC or MAINTENANCE_MODE:
#         return
#     try:
#         response = requests.post(SLACK_WEBHOOK, json={"text": message})
#         if response.status_code == 200:
#             print(f"[Slack] Alert sent: {message}")
#         else:
#             print(f"[Slack] Failed to send alert: {response.status_code} {response.text}")
#         last_alert_time = now
#     except Exception as e:
#         print(f"[Slack] Exception sending alert: {e}")

        

# # -----------------------------
# # Parse log line
# # -----------------------------
# # def parse_log_line(line):
# #     data = {}
# #     parts = line.strip().split()
# #     # Assuming your log format is Nginx combined + custom headers
# #     if len(parts) >= 2:
# #         data["status"] = parts[8] if len(parts) > 8 else "0"
# #         data["upstream_status"] = parts[11] if len(parts) > 11 else "0"
# #         data["pool"] = parts[-2] if len(parts) >= 2 else None
# #     return data


# #.................
# def parse_log_line(line):
#     parts = line.strip().split()
#     data = {}
#     try:
#         data["status"] = int(parts[8]) if len(parts) > 8 else 0
#         data["upstream_status"] = int(parts[11]) if len(parts) > 11 else 0
#         data["latency"] = float(parts[10]) if len(parts) > 10 else 0.0
#         data["upstream_addr"] = parts[9] if len(parts) > 9 else ""
#         data["pool"] = parts[-2] if len(parts) >= 2 else None
#         data["release_id"] = parts[-1] if len(parts) >= 1 else None
#     except (ValueError, IndexError):
#         pass
#     return data
# # -----------------------------
# # Tail the log file reliably
# # -----------------------------
# def tail_log():
#     p = subprocess.Popen(
#         ["tail", "-F", LOG_FILE],
#         stdout=subprocess.PIPE,
#         stderr=subprocess.PIPE,
#         text=True
#     )
#     for line in iter(p.stdout.readline, ''):
#         yield line

        

# # -----------------------------
# # Test Slack connectivity immediately
# # -----------------------------
# send_slack_alert("✅ Watcher started: Slack alerts are active.")

# # -----------------------------
# # Main loop
# # -----------------------------
# for line in tail_log():
#     log = parse_log_line(line)
#     pool = log.get("pool")
#     status = log.get("upstream_status", "0")
    
#     # Detect failover
#     if pool != last_pool and last_pool is not None:
#         send_slack_alert(f"⚠️ Failover detected: {last_pool} → {pool}")
#     last_pool = pool

#     # Track error rate
#     try:
#         error_window.append(int(status) >= 500)
#         if len(error_window) == WINDOW_SIZE:
#             error_rate = sum(error_window) / len(error_window) * 100
#             if error_rate > ERROR_RATE_THRESHOLD:
#                 send_slack_alert(f"🚨 High upstream error rate: {error_rate:.2f}% over last {WINDOW_SIZE} requests")
#     except ValueError:
#         pass  # ignore invalid status values


import os
import subprocess
import time
import json
import requests
from collections import deque

# -----------------------------
# Configuration
# -----------------------------
LOG_FILE = "/var/log/nginx/access.log"
SLACK_WEBHOOK = os.environ.get("SLACK_WEBHOOK_URL")
ERROR_RATE_THRESHOLD = float(os.environ.get("ERROR_RATE_THRESHOLD", 2))
WINDOW_SIZE = int(os.environ.get("WINDOW_SIZE", 200))
ALERT_COOLDOWN_SEC = int(os.environ.get("ALERT_COOLDOWN_SEC", 300))
MAINTENANCE_MODE = os.environ.get("MAINTENANCE_MODE", "0") == "1"

last_pool = None
last_alert_time = 0
error_window = deque(maxlen=WINDOW_SIZE)

# -----------------------------
# Slack alert function
# -----------------------------
def send_slack_alert(message):
    global last_alert_time
    now = time.time()
    if now - last_alert_time < ALERT_COOLDOWN_SEC or MAINTENANCE_MODE:
        return
    try:
        response = requests.post(SLACK_WEBHOOK, json={"text": message})
        if response.status_code == 200:
            print(f"[Slack] Alert sent: {message}")
        else:
            print(f"[Slack] Failed to send alert: {response.status_code} {response.text}")
        last_alert_time = now
    except Exception as e:
        print(f"[Slack] Exception sending alert: {e}")

# -----------------------------
# Parse Nginx log line
# -----------------------------
def parse_log_line(line):
    """
    Expected format (from nginx.conf):
    $remote_addr - $remote_user [$time_local] "$request" $status $body_bytes_sent
    "$http_referer" "$http_user_agent" $request_time $upstream_response_time
    $upstream_addr $upstream_status $sent_http_x_app_pool $sent_http_x_release_id
    """
    parts = line.strip().split()
    data = {}
    try:
        data["status"] = int(parts[5]) if len(parts) > 5 else 0
        data["upstream_status"] = int(parts[12]) if len(parts) > 12 else 0
        data["request_time"] = float(parts[9]) if len(parts) > 9 else 0.0
        data["upstream_response_time"] = float(parts[10]) if len(parts) > 10 else 0.0
        data["upstream_addr"] = parts[11] if len(parts) > 11 else ""
        data["pool"] = parts[13] if len(parts) > 13 else None
        data["release_id"] = parts[14] if len(parts) > 14 else None
    except (ValueError, IndexError):
        pass
    return data

# -----------------------------
# Tail the log file
# -----------------------------
def tail_log():
    p = subprocess.Popen(["tail", "-F", LOG_FILE], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    for line in iter(p.stdout.readline, ''):
        yield line

# -----------------------------
# Test Slack connectivity
# -----------------------------
send_slack_alert("✅ Watcher started: Slack alerts are active.")

# -----------------------------
# Main monitoring loop
# -----------------------------
for line in tail_log():
    log = parse_log_line(line)
    pool = log.get("pool")
    status = log.get("upstream_status", 0)

    # Failover detection
    if pool != last_pool and last_pool is not None:
        send_slack_alert(f"⚠️ Failover detected: {last_pool} → {pool}")
    last_pool = pool

    # Track 5xx error rate
    try:
        error_window.append(int(status) >= 500)
        if len(error_window) == WINDOW_SIZE:
            error_rate = sum(error_window) / len(error_window) * 100
            if error_rate > ERROR_RATE_THRESHOLD:
                send_slack_alert(f"🚨 High upstream error rate: {error_rate:.2f}% over last {WINDOW_SIZE} requests")
    except ValueError:
        pass
