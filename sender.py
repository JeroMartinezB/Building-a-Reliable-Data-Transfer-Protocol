import socket
import random

class Phase3_Sender:
    # Enter your own IP and port info
    def __init__(self, server_ip="10.200.1.60", port=12016):
        """
        Initializes the sender configuration.
        The port is defined once here to avoid repetition.
        """
        self.server_addr = (server_ip, port)
        self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Set a 1-second timeout for ACKs as required for RDT
        self.client_socket.settimeout(1.0)
        self.sequence_number = 0
        self.size = 1024

    def compute_checksum(self, data):
        """Computes a 16-bit internet checksum for data integrity."""
        if len(data) % 2 == 1:
            data += b'\x00'
        
        checksum = 0
        for i in range(0, len(data), 2):
            word = (data[i] << 8) + data[i+1]
            checksum += word
            # Wraparound carry bits
            checksum = (checksum & 0xFFFF) + (checksum >> 16)

        return ~checksum & 0xFFFF

    def perform_handshake(self):
        """Establish connection with the Mars server."""
        print(f"Starting handshake with {self.server_addr}...")
        self.client_socket.sendto(b"START", self.server_addr)
        try:
            ack, _ = self.client_socket.recvfrom(self.size)
            if ack:
                print("Handshake complete!")
                return True
        except socket.timeout:
            print("Handshake failed: No response from Mars.")
            return False

    def send_reliable_packet(self, chunk):
        """
        Implements Stop-and-Wait RDT logic.
        Encapsulates headers, checksums, and the 10% lossy layer.
        """
        checksum = self.compute_checksum(chunk)
        # Create reliable packet header: seq_number|checksum|data
        header = f"{self.sequence_number}|{checksum}|".encode()
        packet = header + chunk

        while True:
            # Simulate 10% packet loss for Phase 3
            if random.random() > 0.1:
                self.client_socket.sendto(packet, self.server_addr)
                print(f"Sent packet {self.sequence_number}")
            else:
                print(f"DROPPED packet {self.sequence_number} (Simulated)")

            try:
                # Wait for ACK
                ack_data, _ = self.client_socket.recvfrom(self.size)
                ack_number = int(ack_data.decode())

                # If ACK matches current sequence number, move to next packet
                if ack_number == self.sequence_number:
                    print(f"Received ACK {ack_number}")
                    self.sequence_number += 1
                    break 
            except socket.timeout:
                print(f"Timeout occurred, resending packet {self.sequence_number}")

    def run_transfer(self, filename="Hawks-IL.jpg"):
        """Main execution loop for reading the file and starting the RDT process."""
        if not self.perform_handshake():
            return

        try:
            with open(filename, "rb") as file:
                while True:
                    chunk = file.read(self.size)
                    if not chunk:
                        break
                    self.send_reliable_packet(chunk)

            # Signal end of transfer
            self.client_socket.sendto(b"END", self.server_addr)
            print("Image sent successfully")
        except FileNotFoundError:
            print(f"Error: The file '{filename}' was not found.")
        finally:
            self.client_socket.close()

if __name__ == "__main__":
    # Create the sender instance and run the file transfer
    sender = Phase3_Sender()
    sender.run_transfer()
