"""
CSMP Client (Custom Simple Message Protocol)
Client implementation with pipelining support and protocol compliance testing
"""

import socket
import time
import json

# Server configuration
SERVER_HOST = "localhost"
SERVER_PORT = 8000

# Protocol configuration
PROTOCOL_VERSION = "CSMP/1.0"
CRLF = "\r\n"
HEADER_DELIMITER = CRLF * 2

class CSMPClient:
    def __init__(self, host=SERVER_HOST, port=SERVER_PORT):
        self.host = host
        self.port = port
        self.sock = None
        self.connected = False
        
        # Statistics
        self.requests_sent = 0
        self.responses_received = 0
    
    def connect(self):
        """Connect to server"""
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((self.host, self.port))
            self.connected = True
            print(f"[CONNECTED] Connected to {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"[ERROR] Connection failed: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from server"""
        if self.sock:
            self.sock.close()
            self.connected = False
            print(f"[DISCONNECTED] Disconnected from server")
    
    def build_request(self, method, path, body=None, headers=None):
        """Build CSMP request"""
        # Request line
        request_line = f"{method.upper()} {path} {PROTOCOL_VERSION}{CRLF}"
        
        # Headers
        headers = headers or {}
        
        # Add Content-Length if body present
        if body is not None:
            if isinstance(body, str):
                body = body.encode('utf-8')
            headers["Content-Length"] = str(len(body))
        
        # Build header section
        header_section = ""
        for key, value in headers.items():
            header_section += f"{key}: {value}{CRLF}"
        
        # Combine
        request = request_line + header_section + CRLF
        
        # Add body
        if body is not None:
            return request.encode('utf-8') + body
        else:
            return request.encode('utf-8')
    
    def parse_response(self, raw_data):
        """Parse CSMP response"""
        try:
            # Split headers and body
            if HEADER_DELIMITER.encode('utf-8') in raw_data:
                header_part, body_part = raw_data.split(HEADER_DELIMITER.encode('utf-8'), 1)
            else:
                header_part = raw_data
                body_part = b""
            
            header_str = header_part.decode('utf-8')
            lines = header_str.split(CRLF)
            
            # Parse status line
            status_line = lines[0]
            parts = status_line.split(None, 2)
            
            version = parts[0]
            code = int(parts[1])
            message = parts[2] if len(parts) > 2 else ""
            
            # Parse headers
            headers = {}
            for i in range(1, len(lines)):
                line = lines[i].strip()
                if not line:
                    continue
                
                if ':' in line:
                    key, value = line.split(':', 1)
                    headers[key.strip()] = value.strip()
            
            # Handle body
            content_length = int(headers.get("Content-Length", 0))
            if content_length > 0:
                body = body_part[:content_length]
            else:
                body = body_part
            
            return {
                "version": version,
                "code": code,
                "message": message,
                "headers": headers,
                "body": body
            }
        
        except Exception as e:
            print(f"[ERROR] Failed to parse response: {e}")
            return None
    
    def send_request(self, method, path, body=None, headers=None):
        """Send single request and receive response"""
        if not self.connected:
            print("[ERROR] Not connected to server")
            return None
        
        try:
            # Build and send request
            request = self.build_request(method, path, body, headers)
            self.sock.send(request)
            self.requests_sent += 1
            
            print(f"\n[SEND] {method} {path}")
            
            # Receive response
            response_data = b""
            while True:
                chunk = self.sock.recv(4096)
                if not chunk:
                    break
                
                response_data += chunk
                
                # Check if we have complete response
                if HEADER_DELIMITER.encode('utf-8') in response_data:
                    # Parse headers to get Content-Length
                    header_part = response_data.split(HEADER_DELIMITER.encode('utf-8'))[0]
                    header_str = header_part.decode('utf-8')
                    
                    content_length = 0
                    for line in header_str.split(CRLF):
                        if line.startswith("Content-Length:"):
                            content_length = int(line.split(':', 1)[1].strip())
                            break
                    
                    # Check if we have complete body
                    body_start = response_data.index(HEADER_DELIMITER.encode('utf-8')) + len(HEADER_DELIMITER.encode('utf-8'))
                    if len(response_data) >= body_start + content_length:
                        break
            
            # Parse response
            response = self.parse_response(response_data)
            self.responses_received += 1
            
            if response:
                print(f"[RECV] {response['code']} {response['message']}")
                return response
            else:
                print("[ERROR] Failed to parse response")
                return None
        
        except Exception as e:
            print(f"[ERROR] Request failed: {e}")
            return None
    
    def send_pipelined_requests(self, requests):
        """Send multiple requests without waiting (pipelining)"""
        if not self.connected:
            print("[ERROR] Not connected to server")
            return []
        
        try:
            print(f"\n[PIPELINE] Sending {len(requests)} requests...")
            
            # Send all requests at once
            for method, path, body, headers in requests:
                request = self.build_request(method, path, body, headers)
                self.sock.send(request)
                self.requests_sent += 1
                print(f"  → {method} {path}")
            
            print(f"[PIPELINE] All requests sent, receiving responses...")
            
            # Receive all responses
            responses = []
            for _ in range(len(requests)):
                response_data = b""
                
                while True:
                    chunk = self.sock.recv(4096)
                    if not chunk:
                        break
                    
                    response_data += chunk
                    
                    # Check if we have complete response
                    if HEADER_DELIMITER.encode('utf-8') in response_data:
                        header_part = response_data.split(HEADER_DELIMITER.encode('utf-8'))[0]
                        header_str = header_part.decode('utf-8')
                        
                        content_length = 0
                        for line in header_str.split(CRLF):
                            if line.startswith("Content-Length:"):
                                content_length = int(line.split(':', 1)[1].strip())
                                break
                        
                        body_start = response_data.index(HEADER_DELIMITER.encode('utf-8')) + len(HEADER_DELIMITER.encode('utf-8'))
                        if len(response_data) >= body_start + content_length:
                            break
                
                response = self.parse_response(response_data)
                self.responses_received += 1
                
                if response:
                    responses.append(response)
                    print(f"  ← {response['code']} {response['message']}")
                else:
                    print("  ← [ERROR] Failed to parse response")
            
            return responses
        
        except Exception as e:
            print(f"[ERROR] Pipelined requests failed: {e}")
            return []
    
    def get(self, path, headers=None):
        """GET request"""
        return self.send_request("GET", path, None, headers)
    
    def post(self, path, body, headers=None):
        """POST request"""
        return self.send_request("POST", path, body, headers)
    
    def put(self, path, body, headers=None):
        """PUT request"""
        return self.send_request("PUT", path, body, headers)
    
    def delete(self, path, headers=None):
        """DELETE request"""
        return self.send_request("DELETE", path, None, headers)
    
    def echo(self, body, headers=None):
        """ECHO request"""
        return self.send_request("ECHO", "/echo", body, headers)
    
    def ping(self):
        """PING request"""
        return self.send_request("PING", "/ping")
    
    def list_resources(self):
        """LIST request"""
        return self.send_request("LIST", "/")

def print_response(response):
    """Pretty print response"""
    if not response:
        return
    
    print(f"\n{'='*60}")
    print(f"Status: {response['code']} {response['message']}")
    print(f"Version: {response['version']}")
    print(f"\nHeaders:")
    for key, value in response['headers'].items():
        print(f"  {key}: {value}")
    
    if response['body']:
        print(f"\nBody ({len(response['body'])} bytes):")
        try:
            body_str = response['body'].decode('utf-8')
            print(f"  {body_str}")
        except:
            print(f"  (binary data)")
    
    print(f"{'='*60}\n")

def run_interactive():
    """Interactive client mode"""
    print(f"{'='*70}")
    print(f"{'CSMP CLIENT - INTERACTIVE MODE':^70}")
    print(f"{'='*70}\n")
    
    client = CSMPClient(SERVER_HOST, SERVER_PORT)
    
    if not client.connect():
        return
    
    print("\nCommands:")
    print("  get <path>              - GET request")
    print("  post <path> <data>      - POST request")
    print("  put <path> <data>       - PUT request")
    print("  delete <path>           - DELETE request")
    print("  echo <data>             - ECHO request")
    print("  ping                    - PING request")
    print("  list                    - LIST resources")
    print("  pipeline                - Send pipelined requests")
    print("  stats                   - Show client statistics")
    print("  exit                    - Exit client")
    print()
    
    try:
        while True:
            user_input = input("csmp> ").strip()
            
            if not user_input:
                continue
            
            parts = user_input.split(maxsplit=2)
            command = parts[0].lower()
            
            if command == "exit" or command == "quit":
                break
            
            elif command == "get":
                if len(parts) < 2:
                    print("Usage: get <path>")
                else:
                    response = client.get(parts[1])
                    print_response(response)
            
            elif command == "post":
                if len(parts) < 3:
                    print("Usage: post <path> <data>")
                else:
                    response = client.post(parts[1], parts[2])
                    print_response(response)
            
            elif command == "put":
                if len(parts) < 3:
                    print("Usage: put <path> <data>")
                else:
                    response = client.put(parts[1], parts[2])
                    print_response(response)
            
            elif command == "delete":
                if len(parts) < 2:
                    print("Usage: delete <path>")
                else:
                    response = client.delete(parts[1])
                    print_response(response)
            
            elif command == "echo":
                if len(parts) < 2:
                    print("Usage: echo <data>")
                else:
                    response = client.echo(parts[1])
                    print_response(response)
            
            elif command == "ping":
                response = client.ping()
                print_response(response)
            
            elif command == "list":
                response = client.list_resources()
                print_response(response)
            
            elif command == "pipeline":
                print("\nSending pipelined requests:")
                requests = [
                    ("POST", "/user/1", "Alice", None),
                    ("POST", "/user/2", "Bob", None),
                    ("GET", "/user/1", None, None),
                    ("GET", "/user/2", None, None),
                    ("LIST", "/", None, None)
                ]
                responses = client.send_pipelined_requests(requests)
                print(f"\nReceived {len(responses)} responses")
            
            elif command == "stats":
                print(f"\n{'='*60}")
                print(f"{'CLIENT STATISTICS':^60}")
                print(f"{'='*60}")
                print(f"Requests Sent:       {client.requests_sent}")
                print(f"Responses Received:  {client.responses_received}")
                print(f"{'='*60}\n")
            
            else:
                print(f"Unknown command: {command}")
    
    except KeyboardInterrupt:
        print("\n")
    finally:
        client.disconnect()

def run_tests():
    """Run protocol compliance tests"""
    print(f"{'='*70}")
    print(f"{'CSMP PROTOCOL COMPLIANCE TESTS':^70}")
    print(f"{'='*70}\n")
    
    client = CSMPClient(SERVER_HOST, SERVER_PORT)
    
    if not client.connect():
        return
    
    tests_passed = 0
    tests_failed = 0
    
    # Test 1: Basic GET/POST
    print("[TEST 1] Basic GET/POST")
    response = client.post("/test/item1", "Hello World")
    if response and response['code'] == 201:
        print("  ✓ POST succeeded")
        tests_passed += 1
    else:
        print("  ✗ POST failed")
        tests_failed += 1
    
    response = client.get("/test/item1")
    if response and response['code'] == 200 and response['body'] == b"Hello World":
        print("  ✓ GET succeeded")
        tests_passed += 1
    else:
        print("  ✗ GET failed")
        tests_failed += 1
    
    # Test 2: PUT/DELETE
    print("\n[TEST 2] PUT/DELETE")
    response = client.put("/test/item1", "Updated")
    if response and response['code'] == 200:
        print("  ✓ PUT succeeded")
        tests_passed += 1
    else:
        print("  ✗ PUT failed")
        tests_failed += 1
    
    response = client.delete("/test/item1")
    if response and response['code'] == 204:
        print("  ✓ DELETE succeeded")
        tests_passed += 1
    else:
        print("  ✗ DELETE failed")
        tests_failed += 1
    
    # Test 3: ECHO
    print("\n[TEST 3] ECHO")
    test_data = "Echo test data 12345"
    response = client.echo(test_data)
    if response and response['code'] == 200 and response['body'].decode('utf-8') == test_data:
        print("  ✓ ECHO succeeded")
        tests_passed += 1
    else:
        print("  ✗ ECHO failed")
        tests_failed += 1
    
    # Test 4: PING
    print("\n[TEST 4] PING")
    response = client.ping()
    if response and response['code'] == 200 and response['body'] == b"PONG":
        print("  ✓ PING succeeded")
        tests_passed += 1
    else:
        print("  ✗ PING failed")
        tests_failed += 1
    
    # Test 5: LIST
    print("\n[TEST 5] LIST")
    response = client.list_resources()
    if response and response['code'] == 200:
        print("  ✓ LIST succeeded")
        tests_passed += 1
    else:
        print("  ✗ LIST failed")
        tests_failed += 1
    
    # Test 6: Pipelining
    print("\n[TEST 6] Pipelining")
    requests = [
        ("POST", "/pipeline/1", "Data1", None),
        ("POST", "/pipeline/2", "Data2", None),
        ("POST", "/pipeline/3", "Data3", None),
        ("GET", "/pipeline/1", None, None),
        ("GET", "/pipeline/2", None, None),
    ]
    responses = client.send_pipelined_requests(requests)
    if len(responses) == 5 and all(r['code'] in [200, 201] for r in responses):
        print("  ✓ Pipelining succeeded")
        tests_passed += 1
    else:
        print("  ✗ Pipelining failed")
        tests_failed += 1
    
    # Test 7: 404 Not Found
    print("\n[TEST 7] 404 Not Found")
    response = client.get("/nonexistent")
    if response and response['code'] == 404:
        print("  ✓ 404 handling succeeded")
        tests_passed += 1
    else:
        print("  ✗ 404 handling failed")
        tests_failed += 1
    
    # Summary
    print(f"\n{'='*70}")
    print(f"{'TEST SUMMARY':^70}")
    print(f"{'='*70}")
    print(f"Tests Passed: {tests_passed}")
    print(f"Tests Failed: {tests_failed}")
    print(f"Success Rate: {tests_passed / (tests_passed + tests_failed) * 100:.1f}%")
    print(f"{'='*70}\n")
    
    client.disconnect()

def main():
    """Main entry point"""
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        run_tests()
    else:
        run_interactive()

if __name__ == "__main__":
    main()
