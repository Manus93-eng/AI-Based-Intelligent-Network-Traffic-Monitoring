
import socket
import json
import time
import csv
import joblib

from feature_extraction import Extractor, FEATURES

# Configuration
UDP_PORT = 5005
FEEDBACK_PORT = 5006

SUSPICIOUS_COUNT = 3
ANOMALY_COUNT = 5
RECOVERY_COUNT = 3

# Load trained model
bundle = joblib.load('network_anomaly_model.pkl')

assert bundle['features'] == FEATURES

models = bundle['models']
thresholds = bundle['thresholds']
timeout = bundle['heartbeat_timeout']

extractor = Extractor(bundle['window_size'])

# Create UDP socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(('0.0.0.0', UDP_PORT))
sock.settimeout(0.1)

start = time.monotonic()

last = {}
bad_streak = {d: 0 for d in models}
good_streak = {d: 0 for d in models}

status = {d: 'WAITING' for d in models}
scores = {d: None for d in models}
rates = {d: None for d in models}
sizes = {d: None for d in models}

alert_ip = None
next_log = start

print("=" * 50)
print("AI NETWORK TRAFFIC MONITORING SYSTEM")
print("Listening on UDP port", UDP_PORT)
print("Press Ctrl+C to stop")
print("=" * 50)

try:

    with open('live_results.csv', 'w', newline='') as f:

        writer = csv.writer(f)

        writer.writerow([
            'timestamp',
            'device_id',
            'packet_rate',
            'packet_size',
            'anomaly_score',
            'threshold',
            'status',
            'seconds_since_packet'
        ])

        f.flush()

        while True:

            try:

                data, addr = sock.recvfrom(65535)
                now = time.monotonic()

                try:
                    message = json.loads(data.decode())
                    device = message['device']

                except (ValueError, KeyError, TypeError):
                    device = None

                if isinstance(device, str) and device in models:

                    # Reset history after a long disconnection
                    if device in last:
                        if now - last[device] > timeout:

                            extractor.reset(device)

                            bad_streak[device] = 0
                            good_streak[device] = 0

                            status[device] = 'WAITING'
                            scores[device] = None
                            rates[device] = None
                            sizes[device] = None

                            print(device, "reconnected")

                    last[device] = now

                    # Automatically identify Node 3
                    if device == 'ESP32_03':
                        alert_ip = addr[0]

                    # Extract traffic features
                    x = extractor.update(
                        device, now, len(data)
                    )

                    if x is not None:

                        score = float(
                            -models[device].score_samples(x)[0]
                        )

                        scores[device] = score

                        rates[device] = float(
                            x['packet_rate'].iloc[0]
                        )

                        sizes[device] = len(data)

                        # AI anomaly prediction
                        if score >= thresholds[device]:

                            bad_streak[device] += 1
                            good_streak[device] = 0

                            if bad_streak[device] >= ANOMALY_COUNT:
                                status[device] = 'ANOMALY'

                            elif bad_streak[device] >= SUSPICIOUS_COUNT:
                                if status[device] != 'ANOMALY':
                                    status[device] = 'SUSPICIOUS'

                        else:

                            good_streak[device] += 1
                            bad_streak[device] = 0

                            if good_streak[device] >= RECOVERY_COUNT:
                                status[device] = 'NORMAL'

            except socket.timeout:
                pass

            now = time.monotonic()

            if now >= next_log:

                current = status.copy()

                # Missing heartbeat detection
                if now - last.get('ESP32_02', start) > timeout:
                    current['ESP32_02'] = 'ANOMALY'

                # Identify unavailable sensor/traffic nodes
                for d in models:
                    if d != 'ESP32_02':
                        if now - last.get(d, start) > timeout:
                            current[d] = 'SUSPICIOUS'

                # Determine overall network status
                if 'ANOMALY' in current.values():

                    overall = 'ANOMALY'

                elif any(v != 'NORMAL' for v in current.values()):

                    overall = 'SUSPICIOUS'

                else:

                    overall = 'NORMAL'

                # Send LED feedback to Node 3
                if alert_ip:

                    try:

                        sock.sendto(
                            overall.encode(),
                            (alert_ip, FEEDBACK_PORT)
                        )

                        print(
                            f"LED feedback sent: {overall} "
                            f"to {alert_ip}"
                        )

                    except OSError as exc:
                        print("LED feedback error:", exc)

                # Save live monitoring results
                for d in models:

                    age = now - last.get(d, start)
                    stale = age > timeout

                    writer.writerow([
                        time.time(),
                        d,
                        0 if stale else rates[d],
                        None if stale else sizes[d],
                        None if stale else scores[d],
                        thresholds[d],
                        current[d],
                        round(age, 2)
                    ])

                f.flush()

                print(current)
                print("Overall:", overall)
                print("-" * 50)

                next_log = now + 1

except KeyboardInterrupt:

    print("\nMonitoring stopped.")
    print("Results saved to live_results.csv")

finally:

    sock.close()
