"""
CSMP Server (Custom Simple Message Protocol)
Implementation of custom application-layer protocol with pipelining support
"""

import socket
import threading
import time
import json
from datetime import datetime

# Server configuration
SERVER_HOST = "0.0.0.0"
SERVER_PORT = 8000
BUFFER_SIZE = 4096

# Protocol configuration
PROTOCOL_VERSION = "CSMP/1.0"
CRLF = "\r\n"
HEADER_DELIMITER = CRLF * 2

# Response codes
RESPONSE_CODES = {
    200: "OK",
    201: "Created",
    204: "No Content",
    400: "Bad Request",
    404: "Not Found",
    405: "Method Not Allowed",
    411: "Length Required",
    413: "Payload Too Large",
    500: "Internal Server Error",
    505: "Protocol Version Not Supported"
}

# In-memory data store
data_store = {}
data_store_lock = threading.Lock()

class CSMPRequest:
    """Parsed CSMP request"""
    def __init__(self):
        self.method = None
        self.path = None
        self.version = None
        self.headers = {}
        self.body = None
        self.raw = None
    
    def __repr__(self):
        return f"<CSMPRequest {self.method} {self.path} {self.version}>"

class CSMPResponse:
    """CSMP response builder"""
    def __init__(self, code=200, body=None, headers=None):
        self.code = code
        self.message = RESPONSE_CODES.get(code, "Unknown")
        self.headers = headers or {}
        self.body = body or b""
        
        # Auto-set Content-Length if body present
        if self.body and "Content-Length" not in self.headers:
            self.headers["Content-Length"] = str(len(self.body))
        
        # Default headers
        if "Server" not in self.headers:
            self.headers["Server"] = f"CSMP-Server/{PROTOCOL_VERSION}"
        if "Date" not in self.headers:
            self.headers["Date"] = datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S GMT")
    
    def to_bytes(self):
        """Convert response to bytes"""
        # Status line
        status_line = f"{PROTOCOL_VERSION} {self.code} {self.message}{CRLF}"
        
        # Headers
        header_lines = ""
        for key, value in self.headers.items():
            header_lines += f"{key}: {value}{CRLF}"
        
        # Combine
        response = status_line + header_lines + CRLF
        
        # Add body if present
        if isinstance(self.body, str):
            self.body = self.body.encode('utf-8')
        
        return response.encode('utf-8') + self.body

class CSMPParser:
    """CSMP protocol parser"""
    
    @staticmethod
    def parse_request(raw_data):
        """Parse raw request data into CSMPRequest object"""
        try:
            # Convert to string for parsing
            if isinstance(raw_data, bytes):
                try:
                    raw_str = raw_data.decode('utf-8')
                except UnicodeDecodeError:
                    # Binary body - split at header delimiter
                    delimiter = HEADER_DELIMITER.encode('utf-8')
                    if delimiter in raw_data:
                        header_part = raw_data[:raw_data.index(delimiter)].decode('utf-8')
                        body_part = raw_data[raw_data.index(delimiter) + len(delimiter):]
                        raw_str = header_part
                    else:
                        return None, "Malformed request: Invalid encoding"
            else:
                raw_str = raw_data
            
            request = CSMPRequest()
            request.raw = raw_data
            
            # Split headers and body
            if HEADER_DELIMITER in raw_str:
                header_section, body_section = raw_str.split(HEADER_DELIMITER, 1)
            else:
                header_section = raw_str
                body_section = ""
            
            # Parse request line
            lines = header_section.split(CRLF)
            if len(lines) < 1:
                return None, "Malformed request: Missing request line"
            
            request_line = lines[0].strip()
            parts = request_line.split()
            
            if len(parts) != 3:
                return None, "Malformed request: Invalid request line format"
            
            request.method = parts[0].upper()
            request.path = parts[1]
            request.version = parts[2]
            
            # Validate version
            if request.version != PROTOCOL_VERSION:
                return None, f"Unsupported protocol version: {request.version}"
            
            # Parse headers
            for i in range(1, len(lines)):
                line = lines[i].strip()
                if not line:
                    continue
                
                if ':' not in line:
                    return None, f"Malformed header: {line}"
                
                key, value = line.split(':', 1)
                request.headers[key.strip()] = value.strip()
            
            # Handle body
            if 'Content-Length' in request.headers:
                content_length = int(request.headers['Content-Length'])
                
                if isinstance(raw_data, bytes):
                    # Extract body from binary data
                    delimiter = HEADER_DELIMITER.encode('utf-8')
                    if delimiter in raw_data:
                        body_start = raw_data.index(delimiter) + len(delimiter)
                        request.body = raw_data[body_start:body_start + content_length]
                else:
                    request.body = body_section[:content_length].encode('utf-8')
                
                # Validate body length
                if len(request.body) != content_length:
                    return None, f"Body length mismatch: expected {content_length}, got {len(request.body)}"
            else:
                request.body = body_section.encode('utf-8') if body_section else b""
            
            return request, None
        
        except Exception as e:
            return None, f"Parser error: {str(e)}"
    
    @staticmethod
    def has_complete_request(data):
        """Check if data contains at least one complete request"""
        try:
            if isinstance(data, bytes):
                data_str = data.decode('utf-8', errors='ignore')
            else:
                data_str = data
            
            # Must have header delimiter
            if HEADER_DELIMITER not in data_str:
                return False
            
            # Parse headers to check for Content-Length
            header_section = data_str.split(HEADER_DELIMITER)[0]
            lines = header_section.split(CRLF)
            
            content_length = 0
            for line in lines[1:]:  # Skip request line
                if line.startswith("Content-Length:"):
                    content_length = int(line.split(':', 1)[1].strip())
                    break
            
            # Check if we have complete body
            if content_length > 0:
                delimiter_bytes = HEADER_DELIMITER.encode('utf-8')
                if isinstance(data, bytes):
                    if delimiter_bytes in data:
                        body_start = data.index(delimiter_bytes) + len(delimiter_bytes)
                        return len(data) >= body_start + content_length
                else:
                    header_end = len(header_section) + len(HEADER_DELIMITER)
                    return len(data_str) >= header_end + content_length
            
            return True  # No body expected
        
        except:
            return False

class CSMPServer:
    def __init__(self, host=SERVER_HOST, port=SERVER_PORT):
        self.host = host
        self.port = port
        
        # Socket
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((self.host, self.port))
        self.sock.listen(10)
        
        # Running flag
        self.running = True
        
        # Statistics
        self.total_connections = 0
        self.total_requests = 0
        self.malformed_requests = 0
        self.requests_by_method = {}
        
        print(f"[SERVER] CSMP Server started on {self.host}:{self.port}")
        print(f"[SERVER] Protocol: {PROTOCOL_VERSION}")
        print(f"[SERVER] Pipelining: Enabled")
    
    def handle_client(self, client_sock, addr):
        """Handle client connection with pipelining support"""
        self.total_connections += 1
        print(f"\n[CONNECT] Client {addr[0]}:{addr[1]} connected")
        
        buffer = b""
        keep_alive = True
        
        try:
            while keep_alive and self.running:
                # Receive data
                chunk = client_sock.recv(BUFFER_SIZE)
                if not chunk:
                    break
                
                buffer += chunk
                
                # Process all complete requests in buffer (pipelining)
                while CSMPParser.has_complete_request(buffer):
                    # Parse request
                    request, error = CSMPParser.parse_request(buffer)
                    
                    if error:
                        # Malformed request
                        self.malformed_requests += 1
                        print(f"[ERROR] Malformed request from {addr[0]}:{addr[1]}: {error}")
                        
                        response = CSMPResponse(400, error.encode('utf-8'))
                        client_sock.send(response.to_bytes())
                        keep_alive = False
                        break
                    
                    # Log request
                    self.total_requests += 1
                    self.requests_by_method[request.method] = self.requests_by_method.get(request.method, 0) + 1
                    print(f"[REQUEST] {request.method} {request.path} from {addr[0]}:{addr[1]}")
                    
                    # Handle request
                    response = self.handle_request(request)
                    
                    # Send response
                    client_sock.send(response.to_bytes())
                    
                    # Check Connection header
                    if request.headers.get("Connection", "").lower() == "close":
                        keep_alive = False
                        break
                    
                    # Remove processed request from buffer
                    # Calculate request length
                    delimiter = HEADER_DELIMITER.encode('utf-8')
                    if delimiter in buffer:
                        header_end = buffer.index(delimiter) + len(delimiter)
                        content_length = 0
                        
                        # Extract Content-Length
                        header_part = buffer[:header_end].decode('utf-8', errors='ignore')
                        for line in header_part.split(CRLF):
                            if line.startswith("Content-Length:"):
                                content_length = int(line.split(':', 1)[1].strip())
                                break
                        
                        request_length = header_end + content_length
                        buffer = buffer[request_length:]
                    else:
                        break
        
        except Exception as e:
            print(f"[ERROR] Client handler error: {e}")
        finally:
            client_sock.close()
            print(f"[DISCONNECT] Client {addr[0]}:{addr[1]} disconnected")
    
    def handle_request(self, request):
        """Handle parsed request and return response"""
        try:
            method = request.method
            path = request.path
            
            # Route to method handlers
            if method == "GET":
                return self.handle_get(request)
            elif method == "POST":
                return self.handle_post(request)
            elif method == "PUT":
                return self.handle_put(request)
            elif method == "DELETE":
                return self.handle_delete(request)
            elif method == "ECHO":
                return self.handle_echo(request)
            elif method == "PING":
                return self.handle_ping(request)
            elif method == "LIST":
                return self.handle_list(request)
            else:
                return CSMPResponse(405, f"Method {method} not allowed".encode('utf-8'))
        
        except Exception as e:
            print(f"[ERROR] Request handler error: {e}")
            return CSMPResponse(500, f"Internal server error: {str(e)}".encode('utf-8'))
    
    def handle_get(self, request):
        """Handle GET request"""
        path = request.path
        
        with data_store_lock:
            if path in data_store:
                data = data_store[path]
                headers = {"Content-Type": "application/octet-stream"}
                return CSMPResponse(200, data, headers)
            else:
                return CSMPResponse(404, b"Not Found")
    
    def handle_post(self, request):
        """Handle POST request"""
        path = request.path
        
        if not request.body:
            return CSMPResponse(400, b"Body required for POST")
        
        with data_store_lock:
            if path in data_store:
                return CSMPResponse(400, b"Resource already exists. Use PUT to update.")
            
            data_store[path] = request.body
        
        headers = {"Location": path}
        return CSMPResponse(201, f"Created at {path}".encode('utf-8'), headers)
    
    def handle_put(self, request):
        """Handle PUT request"""
        path = request.path
        
        if not request.body:
            return CSMPResponse(400, b"Body required for PUT")
        
        with data_store_lock:
            data_store[path] = request.body
        
        return CSMPResponse(200, f"Updated {path}".encode('utf-8'))
    
    def handle_delete(self, request):
        """Handle DELETE request"""
        path = request.path
        
        with data_store_lock:
            if path in data_store:
                del data_store[path]
                return CSMPResponse(204)
            else:
                return CSMPResponse(404, b"Not Found")
    
    def handle_echo(self, request):
        """Handle ECHO request (returns request body)"""
        headers = {"Content-Type": request.headers.get("Content-Type", "text/plain")}
        return CSMPResponse(200, request.body, headers)
    
    def handle_ping(self, request):
        """Handle PING request"""
        return CSMPResponse(200, b"PONG")
    
    def handle_list(self, request):
        """Handle LIST request (list all resources)"""
        with data_store_lock:
            resources = list(data_store.keys())
        
        body = json.dumps({"resources": resources, "count": len(resources)}).encode('utf-8')
        headers = {"Content-Type": "application/json"}
        return CSMPResponse(200, body, headers)
    
    def run(self):
        """Run server"""
        print(f"[SERVER] Listening for connections...")
        print(f"[SERVER] Commands: 'stats', 'data', 'quit'\n")
        
        # Start command input thread
        command_thread = threading.Thread(target=self.handle_commands, daemon=True)
        command_thread.start()
        
        try:
            while self.running:
                client_sock, addr = self.sock.accept()
                
                # Handle in new thread
                handler = threading.Thread(
                    target=self.handle_client,
                    args=(client_sock, addr),
                    daemon=True
                )
                handler.start()
        
        except KeyboardInterrupt:
            print("\n[SERVER] Shutting down...")
        finally:
            self.sock.close()
    
    def handle_commands(self):
        """Handle server commands"""
        while self.running:
            try:
                cmd = input().strip().lower()
                
                if cmd == "stats":
                    self.print_stats()
                elif cmd == "data":
                    self.print_data()
                elif cmd == "quit" or cmd == "exit":
                    self.running = False
                    print("[SERVER] Stopping...")
                    break
                elif cmd == "help":
                    print("\nCommands:")
                    print("  stats - Show server statistics")
                    print("  data  - Show stored data")
                    print("  quit  - Stop server")
                    print("  help  - Show this help\n")
            except:
                break
    
    def print_stats(self):
        """Print server statistics"""
        print(f"\n{'='*60}")
        print(f"{'SERVER STATISTICS':^60}")
        print(f"{'='*60}")
        print(f"Total Connections:   {self.total_connections}")
        print(f"Total Requests:      {self.total_requests}")
        print(f"Malformed Requests:  {self.malformed_requests}")
        print(f"\nRequests by Method:")
        for method, count in sorted(self.requests_by_method.items()):
            print(f"  {method:<10} {count:>5}")
        
        with data_store_lock:
            print(f"\nData Store:          {len(data_store)} resources")
        
        print(f"{'='*60}\n")
    
    def print_data(self):
        """Print stored data"""
        with data_store_lock:
            if not data_store:
                print("\n[INFO] No data stored\n")
                return
            
            print(f"\n{'='*60}")
            print(f"{'STORED DATA':^60}")
            print(f"{'='*60}")
            
            for path, data in data_store.items():
                size = len(data)
                preview = data[:50].decode('utf-8', errors='ignore') if size > 0 else "(empty)"
                if size > 50:
                    preview += "..."
                print(f"{path}")
                print(f"  Size: {size} bytes")
                print(f"  Preview: {preview}")
                print()
            
            print(f"{'='*60}\n")

def main():
    """Main entry point"""
    import sys
    
    port = SERVER_PORT
    
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print(f"Invalid port: {sys.argv[1]}")
            sys.exit(1)
    
    server = CSMPServer(SERVER_HOST, port)
    server.run()

if __name__ == "__main__":
    main()
