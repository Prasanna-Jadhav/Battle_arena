import socket

HOST = '127.0.0.1'
PORT = 5555

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect((HOST, PORT))

while True:
    msg = input("Enter message: ")
    client.send(msg.encode())

    data = client.recv(1024)
    print("Server says:", data.decode())