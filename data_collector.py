import socket
import json
import csv
import time
from datetime import datetime

# UDP configuration
UDP_IP = "0.0.0.0"
UDP_PORT = 5005

# Create CSV filename
session = input("Enter dataset name: ").strip()

filename = session + "_" + datetime.now().strftime(
    "%Y%m%d_%H%M%S"
) + ".csv"

# Create UDP socket
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((UDP_IP, UDP_PORT))

# Store previous packet arrival times
previous_times = {}

# Packet counters
packet_counts = {
    "ESP32_01": 0,
    "ESP32_02": 0,
    "ESP32_03": 0
}

start_time = time.monotonic()

print("\nData collection started")
print("Saving data to:", filename)
print("Press Ctrl+C to stop\n")

try:

    with open(filename, "w", newline="") as file:

        writer = csv.writer(file)

        writer.writerow([
            "timestamp",
            "elapsed_time",
            "device_id",
            "source_ip",
            "packet_size",
            "sequence",
            "interarrival_time",
            "traffic_mode",
            "label"
        ])

        while True:

            data, address = sock.recvfrom(65535)

            timestamp = time.time()
            current_time = time.monotonic()

            try:
                message = json.loads(data.decode())

                device_id = message["device"]
                sequence = message["seq"]
                mode = message["mode"]

            except (ValueError, KeyError, TypeError):
                continue

            if device_id not in packet_counts:
                continue

            packet_size = len(data)

            # Calculate packet arrival interval
            if device_id in previous_times:

                interarrival = (
                    current_time - previous_times[device_id]
                )

            else:
                interarrival = None

            previous_times[device_id] = current_time

            # Normal = 0, Abnormal = 1
            label = 0 if mode == "NORMAL" else 1

            elapsed_time = current_time - start_time

            # Save data into CSV
            writer.writerow([
                timestamp,
                round(elapsed_time, 6),
                device_id,
                address[0],
                packet_size,
                sequence,
                interarrival,
                mode,
                label
            ])

            file.flush()

            packet_counts[device_id] += 1

            print(
                f"Device: {device_id} | "
                f"Mode: {mode} | "
                f"Size: {packet_size} bytes | "
                f"Seq: {sequence} | "
                f"Label: {label}"
            )

except KeyboardInterrupt:

    print("\nData collection stopped")

finally:

    sock.close()

    print("\nDataset saved:", filename)

    print("\nTotal packets received:")

    for device, count in packet_counts.items():
        print(device, ":", count)

    print("Total:", sum(packet_counts.values())) 