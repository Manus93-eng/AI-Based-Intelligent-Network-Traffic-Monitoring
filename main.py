import socket

UDP_IP = "0.0.0.0"
UDP_PORT = 5005

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind((UDP_IP, UDP_PORT))

print("Waiting for ESP32 data...")

while True:
    data, address = sock.recvfrom(65535)

    print("Sender IP:", address[0])
    print("Received data:", data.decode())
    print("Packet size:", len(data), "bytes")
    print("--------------------------------")