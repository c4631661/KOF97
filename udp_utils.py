import socket
from PyQt6.QtCore import QThread, pyqtSignal

class UdpNotifier:
    def __init__(self, ip="127.0.0.1", port=23333):
        self.target_ip = ip
        self.target_port = port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        
    def send_refresh_signal(self):
        try:
            msg = "sx"
            # Use 'gbk' for E-Language compatibility if needed, though ascii 'sx' is same.
            # The issue is likely E-Language reading past the buffer or expecting null termination.
            # Let's add a null terminator just in case.
            data = msg.encode('utf-8') + b'\0'
            self.sock.sendto(data, (self.target_ip, self.target_port))
        except Exception as e:
            print(f"Failed to send UDP signal: {e}")

class UdpReceiverThread(QThread):
    message_received = pyqtSignal(str)

    def __init__(self, port=23334):
        super().__init__()
        self.port = port
        self.running = True
        self.sock = None

    def run(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            # Bind to all interfaces or localhost
            self.sock.bind(('0.0.0.0', self.port))
            # Set timeout to allow thread to stop gracefully
            self.sock.settimeout(1.0)
            
            while self.running:
                try:
                    data, addr = self.sock.recvfrom(4096)
                    # Try decoding with common encodings
                    try:
                        text = data.decode('utf-8')
                    except UnicodeDecodeError:
                        try:
                            text = data.decode('gbk')
                        except UnicodeDecodeError:
                            text = str(data)
                    
                    # Remove null terminators if present
                    text = text.replace('\0', '')
                    self.message_received.emit(text)
                except socket.timeout:
                    continue
                except Exception as e:
                    self.message_received.emit(f"Error receiving data: {e}")
                    
        except Exception as e:
            self.message_received.emit(f"Socket bind error: {e}")
        finally:
            if self.sock:
                self.sock.close()

    def stop(self):
        self.running = False
        self.wait()

# Global instance for easy access
notifier = UdpNotifier()
