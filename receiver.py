import socket

class RDTReceiver:
    def __init__(self, port=12016):
        """
        Initializes the receiver configuration.
        The port is managed here in a single location to avoid repetition and ensure is consistent throughout.
        """
        self.port = port
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Bind to assigned team port range (Team 4: 12016-12020)
        self.server_socket.bind(("0.0.0.0", self.port))
        self.expected_sequence = 0
        self.size = 1024
        print(f"Receiver ready on port {self.port}")

    def compute_checksum(self, data):
        """Computes a 16-bit internet checksum to verify data integrity."""
        if len(data) % 2 == 1:
            data += b'\x00'
        
        checksum = 0
        for i in range(0, len(data), 2):
            word = (data[i] << 8) + data[i+1]
            checksum += word
            checksum = (checksum & 0xFFFF) + (checksum >> 16)

        return ~checksum & 0xFFFF

    def perform_handshake(self):
        """Establish the initial connection with Moon."""
        data, addr = self.server_socket.recvfrom(self.size)
        if data == b"START":
            print(f"Handshake received from {addr}")
            self.server_socket.sendto(b"ACK", addr)
            return addr
        return None

    def process_packet(self, data):
        """Encapsulates the logic to split and validate arriving packets."""
        try:
            # Header format: seq_number|checksum|data
            parts = data.split(b"|", 2)
            sequence_number = int(parts[0].decode())
            recovered_checksum = int(parts[1].decode())
            chunk = parts[2]
            return sequence_number, recovered_checksum, chunk
        except (IndexError, ValueError):
            print("Corrupted packet structure")
            return None

    def run_receiver(self, output_file="received.jpg"):
        """Main execution loop for Phase 2 and Phase 3 file transfer."""
        addr = self.perform_handshake()
        if not addr:
            return

        with open(output_file, "wb") as file:
            while True:
                # Buffer size is larger to accommodate headers
                data, addr = self.server_socket.recvfrom(2048)

                if data == b"END":
                    print("Image received successfully")
                    break
                
                packet_info = self.process_packet(data)
                if not packet_info:
                    continue

                sequence_number, recovered_checksum, chunk = packet_info
                checksum = self.compute_checksum(chunk)

                print(f"Packet {sequence_number} received (expected {self.expected_sequence})")

                # Verify Sequence Number and Checksum integrity
                if sequence_number == self.expected_sequence and recovered_checksum == checksum:
                    file.write(chunk)
                    # Acknowledge successfully received, in-order packet
                    self.server_socket.sendto(str(sequence_number).encode(), addr)
                    print(f"ACK sent for packet {sequence_number}")
                    self.expected_sequence += 1
                else:
                    print(f"Packet {sequence_number} discarded: Corrupted or Out-of-Order")
                    # Resend ACK for the last successfully received packet
                    ack_to_send = self.expected_sequence - 1
                    self.server_socket.sendto(str(ack_to_send).encode(), addr)
                    print(f"Resent ACK {ack_to_send}")

if __name__ == "__main__":
    # Create the receiver instance and run it
    receiver = RDTReceiver()
    receiver.run_receiver()
    