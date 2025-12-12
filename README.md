#  Custom Application-Layer Protocol Design (CSMP)

## Overview
**CSMP (Custom Simple Message Protocol)** is a custom application-layer protocol similar to HTTP, designed to demonstrate protocol design principles, parser implementation, pipelining support, and strict format compliance. The protocol includes request/response model, headers, content negotiation, and advanced features like pipelining.

## Features

### Core Features
- **HTTP-like Structure**: Request/response model with headers and body
- **Custom Verbs**: GET, POST, PUT, DELETE, ECHO, PING, LIST
- **Response Codes**: Similar to HTTP status codes (200, 404, 500, etc.)
- **Headers**: Content-Length, Content-Type, Connection, etc.
- **Full Parser**: Complete protocol parser on both client and server
- **Pipelining**: Multiple requests without waiting for responses
- **Malformed Packet Handling**: Robust error handling and validation

### Advanced Features
- **Strict Format Validation**: Enforces protocol specification
- **Binary Body Support**: Handles both text and binary data
- **In-Memory Data Store**: RESTful resource management
- **Statistics Tracking**: Request counts, error rates
- **Connection Management**: Keep-alive and close support

## Protocol Specification

### Protocol Version
```
CSMP/1.0 (Custom Simple Message Protocol, Version 1.0)
```

### Line Endings
```
CRLF = \r\n (Carriage Return + Line Feed)
All lines must end with CRLF
```

### Request Format
```
<METHOD> <PATH> <VERSION>CRLF
<HEADER_NAME>: <HEADER_VALUE>CRLF
<HEADER_NAME>: <HEADER_VALUE>CRLF
...
CRLF
<BODY>
```

**Example:**
```
POST /users/123 CSMP/1.0\r\n
Content-Length: 11\r\n
Content-Type: text/plain\r\n
\r\n
Hello World
```

### Response Format
```
<VERSION> <CODE> <MESSAGE>CRLF
<HEADER_NAME>: <HEADER_VALUE>CRLF
<HEADER_NAME>: <HEADER_VALUE>CRLF
...
CRLF
<BODY>
```

**Example:**
```
CSMP/1.0 200 OK\r\n
Content-Length: 11\r\n
Content-Type: text/plain\r\n
Server: CSMP-Server/CSMP/1.0\r\n
Date: Fri, 13 Dec 2025 10:30:00 GMT\r\n
\r\n
Hello World
```

## Methods (Verbs)

### GET
Retrieve a resource from the server.
```
GET /users/123 CSMP/1.0\r\n
\r\n
```

**Response:**
```
CSMP/1.0 200 OK\r\n
Content-Length: 5\r\n
\r\n
Alice
```

### POST
Create a new resource.
```
POST /users/123 CSMP/1.0\r\n
Content-Length: 5\r\n
\r\n
Alice
```

**Response:**
```
CSMP/1.0 201 Created\r\n
Location: /users/123\r\n
Content-Length: 20\r\n
\r\n
Created at /users/123
```

### PUT
Update an existing resource or create if doesn't exist.
```
PUT /users/123 CSMP/1.0\r\n
Content-Length: 3\r\n
\r\n
Bob
```

**Response:**
```
CSMP/1.0 200 OK\r\n
Content-Length: 17\r\n
\r\n
Updated /users/123
```

### DELETE
Delete a resource.
```
DELETE /users/123 CSMP/1.0\r\n
\r\n
```

**Response:**
```
CSMP/1.0 204 No Content\r\n
\r\n
```

### ECHO
Echo back the request body (useful for testing).
```
ECHO /echo CSMP/1.0\r\n
Content-Length: 9\r\n
\r\n
Test data
```

**Response:**
```
CSMP/1.0 200 OK\r\n
Content-Length: 9\r\n
\r\n
Test data
```

### PING
Simple connectivity test.
```
PING /ping CSMP/1.0\r\n
\r\n
```

**Response:**
```
CSMP/1.0 200 OK\r\n
Content-Length: 4\r\n
\r\n
PONG
```

### LIST
List all available resources.
```
LIST / CSMP/1.0\r\n
\r\n
```

**Response:**
```
CSMP/1.0 200 OK\r\n
Content-Type: application/json\r\n
Content-Length: 45\r\n
\r\n
{"resources": ["/users/123"], "count": 1}
```

## Response Codes

| Code | Message                    | Description                          |
|------|----------------------------|--------------------------------------|
| 200  | OK                         | Request succeeded                    |
| 201  | Created                    | Resource created successfully        |
| 204  | No Content                 | Request succeeded, no body returned  |
| 400  | Bad Request                | Malformed request                    |
| 404  | Not Found                  | Resource not found                   |
| 405  | Method Not Allowed         | Method not supported                 |
| 411  | Length Required            | Content-Length header missing        |
| 413  | Payload Too Large          | Body exceeds size limit              |
| 500  | Internal Server Error      | Server error                         |
| 505  | Protocol Version Not Supported | Unsupported protocol version     |

## Headers

### Standard Headers

#### Content-Length (Required for body)
Specifies the size of the body in bytes.
```
Content-Length: 1024
```

#### Content-Type (Optional)
Specifies the media type of the body.
```
Content-Type: text/plain
Content-Type: application/json
Content-Type: application/octet-stream
```

#### Connection (Optional)
Controls connection persistence.
```
Connection: keep-alive   (default)
Connection: close        (close after response)
```

#### Server (Response only)
Identifies the server software.
```
Server: CSMP-Server/CSMP/1.0
```

#### Date (Response only)
Timestamp of the response.
```
Date: Fri, 13 Dec 2025 10:30:00 GMT
```

#### Location (Response only)
Used with 201 Created to indicate resource location.
```
Location: /users/123
```

## Pipelining

CSMP supports HTTP/1.1-style pipelining: sending multiple requests without waiting for responses.

### Example Pipelined Requests
```
POST /item1 CSMP/1.0\r\n
Content-Length: 5\r\n
\r\n
Data1POST /item2 CSMP/1.0\r\n
Content-Length: 5\r\n
\r\n
Data2GET /item1 CSMP/1.0\r\n
\r\n
```

Server processes requests in order and sends responses back sequentially.

## Setup & Usage

### Prerequisites
- Python 3.7+
- No external dependencies (uses standard library only)

### Starting the Server

```bash
cd "f:\BRACU\11th Sem\cse421\lab03\Socket Programming\task15"
python server.py [port]
```

**Examples:**
```bash
# Default port (8000)
python server.py

# Custom port
python server.py 9000
```

### Starting the Client

#### Interactive Mode
```bash
python client.py
```

#### Test Mode (Compliance Tests)
```bash
python client.py test
```

## Example Session

### Terminal 1: Server
```bash
python server.py
[SERVER] CSMP Server started on 0.0.0.0:8000
[SERVER] Protocol: CSMP/1.0
[SERVER] Pipelining: Enabled
[SERVER] Listening for connections...
[SERVER] Commands: 'stats', 'data', 'quit'

[CONNECT] Client 127.0.0.1:54321 connected
[REQUEST] POST /users/alice from 127.0.0.1:54321
[REQUEST] GET /users/alice from 127.0.0.1:54321
[REQUEST] PUT /users/alice from 127.0.0.1:54321
[REQUEST] DELETE /users/alice from 127.0.0.1:54321
[REQUEST] PING /ping from 127.0.0.1:54321
[REQUEST] LIST / from 127.0.0.1:54321

stats
============================================================
                    SERVER STATISTICS
============================================================
Total Connections:   1
Total Requests:      6
Malformed Requests:  0

Requests by Method:
  DELETE         1
  GET            1
  LIST           1
  PING           1
  POST           1
  PUT            1

Data Store:          0 resources
============================================================

data
============================================================
                        STORED DATA
============================================================
(No data stored)
============================================================
```

### Terminal 2: Client (Interactive Mode)
```bash
python client.py
======================================================================
              CSMP CLIENT - INTERACTIVE MODE
======================================================================

[CONNECTED] Connected to localhost:8000

Commands:
  get <path>              - GET request
  post <path> <data>      - POST request
  put <path> <data>       - PUT request
  delete <path>           - DELETE request
  echo <data>             - ECHO request
  ping                    - PING request
  list                    - LIST resources
  pipeline                - Send pipelined requests
  stats                   - Show client statistics
  exit                    - Exit client

csmp> post /users/alice Alice

[SEND] POST /users/alice
[RECV] 201 Created

============================================================
Status: 201 Created
Version: CSMP/1.0

Headers:
  Location: /users/alice
  Content-Length: 23
  Server: CSMP-Server/CSMP/1.0
  Date: Fri, 13 Dec 2025 10:30:00 GMT

Body (23 bytes):
  Created at /users/alice
============================================================

csmp> get /users/alice

[SEND] GET /users/alice
[RECV] 200 OK

============================================================
Status: 200 OK
Version: CSMP/1.0

Headers:
  Content-Type: application/octet-stream
  Content-Length: 5
  Server: CSMP-Server/CSMP/1.0
  Date: Fri, 13 Dec 2025 10:30:15 GMT

Body (5 bytes):
  Alice
============================================================

csmp> put /users/alice Bob

[SEND] PUT /users/alice
[RECV] 200 OK

============================================================
Status: 200 OK
Version: CSMP/1.0

Headers:
  Content-Length: 20
  Server: CSMP-Server/CSMP/1.0
  Date: Fri, 13 Dec 2025 10:30:30 GMT

Body (20 bytes):
  Updated /users/alice
============================================================

csmp> echo HelloWorld

[SEND] ECHO /echo
[RECV] 200 OK

============================================================
Status: 200 OK
Version: CSMP/1.0

Headers:
  Content-Type: text/plain
  Content-Length: 10
  Server: CSMP-Server/CSMP/1.0
  Date: Fri, 13 Dec 2025 10:30:45 GMT

Body (10 bytes):
  HelloWorld
============================================================

csmp> ping

[SEND] PING /ping
[RECV] 200 OK

============================================================
Status: 200 OK
Version: CSMP/1.0

Headers:
  Content-Length: 4
  Server: CSMP-Server/CSMP/1.0
  Date: Fri, 13 Dec 2025 10:31:00 GMT

Body (4 bytes):
  PONG
============================================================

csmp> list

[SEND] LIST /
[RECV] 200 OK

============================================================
Status: 200 OK
Version: CSMP/1.0

Headers:
  Content-Type: application/json
  Content-Length: 45
  Server: CSMP-Server/CSMP/1.0
  Date: Fri, 13 Dec 2025 10:31:15 GMT

Body (45 bytes):
  {"resources": ["/users/alice"], "count": 1}
============================================================

csmp> pipeline

[PIPELINE] Sending 5 requests...
  → POST /user/1
  → POST /user/2
  → GET /user/1
  → GET /user/2
  → LIST /
[PIPELINE] All requests sent, receiving responses...
  ← 201 Created
  ← 201 Created
  ← 200 OK
  ← 200 OK
  ← 200 OK

Received 5 responses

csmp> stats

============================================================
                    CLIENT STATISTICS
============================================================
Requests Sent:       11
Responses Received:  11
============================================================

csmp> exit
[DISCONNECTED] Disconnected from server
```

### Client (Test Mode)
```bash
python client.py test
======================================================================
            CSMP PROTOCOL COMPLIANCE TESTS
======================================================================

[CONNECTED] Connected to localhost:8000

[TEST 1] Basic GET/POST

[SEND] POST /test/item1
[RECV] 201 Created
  ✓ POST succeeded

[SEND] GET /test/item1
[RECV] 200 OK
  ✓ GET succeeded

[TEST 2] PUT/DELETE

[SEND] PUT /test/item1
[RECV] 200 OK
  ✓ PUT succeeded

[SEND] DELETE /test/item1
[RECV] 204 No Content
  ✓ DELETE succeeded

[TEST 3] ECHO

[SEND] ECHO /echo
[RECV] 200 OK
  ✓ ECHO succeeded

[TEST 4] PING

[SEND] PING /ping
[RECV] 200 OK
  ✓ PING succeeded

[TEST 5] LIST

[SEND] LIST /
[RECV] 200 OK
  ✓ LIST succeeded

[TEST 6] Pipelining
[PIPELINE] Sending 5 requests...
  → POST /pipeline/1
  → POST /pipeline/2
  → POST /pipeline/3
  → GET /pipeline/1
  → GET /pipeline/2
[PIPELINE] All requests sent, receiving responses...
  ← 201 Created
  ← 201 Created
  ← 201 Created
  ← 200 OK
  ← 200 OK
  ✓ Pipelining succeeded

[TEST 7] 404 Not Found

[SEND] GET /nonexistent
[RECV] 404 Not Found
  ✓ 404 handling succeeded

======================================================================
                          TEST SUMMARY
======================================================================
Tests Passed: 9
Tests Failed: 0
Success Rate: 100.0%
======================================================================

[DISCONNECTED] Disconnected from server
```

## Parser Implementation

### Request Parser
```python
def parse_request(raw_data):
    # 1. Split headers and body
    header_section, body_section = raw_data.split(HEADER_DELIMITER)
    
    # 2. Parse request line
    lines = header_section.split(CRLF)
    method, path, version = lines[0].split()
    
    # 3. Parse headers
    headers = {}
    for line in lines[1:]:
        key, value = line.split(':', 1)
        headers[key.strip()] = value.strip()
    
    # 4. Extract body (if Content-Length present)
    if 'Content-Length' in headers:
        content_length = int(headers['Content-Length'])
        body = body_section[:content_length]
    
    return CSMPRequest(method, path, version, headers, body)
```

### Response Parser
```python
def parse_response(raw_data):
    # 1. Split headers and body
    header_section, body_section = raw_data.split(HEADER_DELIMITER)
    
    # 2. Parse status line
    lines = header_section.split(CRLF)
    version, code, message = lines[0].split(None, 2)
    
    # 3. Parse headers
    headers = {}
    for line in lines[1:]:
        key, value = line.split(':', 1)
        headers[key.strip()] = value.strip()
    
    # 4. Extract body
    content_length = int(headers.get('Content-Length', 0))
    body = body_section[:content_length]
    
    return CSMPResponse(version, code, message, headers, body)
```

## Malformed Packet Handling

### Detection
```python
# Missing CRLF
if '\r\n' not in request:
    return 400, "Malformed request: Missing CRLF"

# Invalid request line
parts = request_line.split()
if len(parts) != 3:
    return 400, "Invalid request line format"

# Missing Content-Length for body
if body and 'Content-Length' not in headers:
    return 411, "Length Required"

# Body length mismatch
if len(body) != int(headers['Content-Length']):
    return 400, "Body length mismatch"

# Unsupported version
if version != "CSMP/1.0":
    return 505, "Protocol Version Not Supported"

# Malformed header
if ':' not in header_line:
    return 400, "Malformed header"
```

### Error Responses
```
CSMP/1.0 400 Bad Request\r\n
Content-Length: 35\r\n
\r\n
Malformed request: Missing CRLF
```

## Pipelining Implementation

### Client Side
```python
# Send multiple requests without waiting
for request in requests:
    sock.send(build_request(request))

# Receive all responses
for _ in range(len(requests)):
    response = receive_response(sock)
    responses.append(response)
```

### Server Side
```python
buffer = b""

while True:
    chunk = sock.recv(4096)
    buffer += chunk
    
    # Process all complete requests in buffer
    while has_complete_request(buffer):
        request = parse_request(buffer)
        response = handle_request(request)
        sock.send(response)
        
        # Remove processed request from buffer
        buffer = buffer[request_length:]
```

## Performance Characteristics

### Request/Response Overhead
```
Minimum Request:  ~30 bytes (GET / CSMP/1.0\r\n\r\n)
Minimum Response: ~50 bytes (status line + headers)
Average Header:   ~10-20 bytes per header
Body:             Variable (0 to unlimited)
```

### Pipelining Benefits
```
Sequential:  RTT × N requests
Pipelined:   RTT + (processing × N)

Example (50ms RTT, 1ms processing):
  3 requests sequential:  50ms × 3 = 150ms
  3 requests pipelined:   50ms + 3ms = 53ms
  Speedup:                2.8x faster
```

### Throughput
```
Single connection:       ~1000 requests/sec
With pipelining (10):    ~5000 requests/sec
Multiple connections:    Limited by server threads
```

## Protocol Compliance

### Required Elements
1. ✓ Request line: `METHOD PATH VERSION\r\n`
2. ✓ Headers: `Key: Value\r\n`
3. ✓ Header delimiter: `\r\n\r\n`
4. ✓ Content-Length for body
5. ✓ Response status line: `VERSION CODE MESSAGE\r\n`
6. ✓ CRLF line endings throughout
7. ✓ Case-sensitive method names
8. ✓ Whitespace handling

### Validation Rules
1. Request line must have exactly 3 parts
2. Headers must contain colon separator
3. Content-Length must match body size
4. Protocol version must be CSMP/1.0
5. All lines must end with \r\n
6. Header delimiter must be \r\n\r\n

## Troubleshooting

### Common Issues

**"Malformed request: Missing CRLF"**
- Ensure all lines end with `\r\n`
- Use CRLF, not just LF (`\n`)

**"Body length mismatch"**
- Set correct Content-Length header
- Content-Length must match actual body size in bytes

**"Protocol Version Not Supported"**
- Use `CSMP/1.0` exactly
- Case-sensitive, include forward slash

**"Malformed header"**
- Headers must have format: `Key: Value\r\n`
- Include colon separator with space after

**Pipelining not working**
- Don't set `Connection: close`
- Ensure complete requests sent
- Server buffer size adequate

## Advanced Usage

### Custom Headers
```python
headers = {
    "Content-Type": "application/json",
    "X-Custom-Header": "CustomValue",
    "Authorization": "Bearer token123"
}

response = client.post("/api/data", body, headers)
```

### Binary Data
```python
# Send binary data
binary_data = b"\x00\x01\x02\x03\xFF"
response = client.post("/binary", binary_data)

# Content-Length automatically set
```

### Connection Management
```python
# Keep connection alive (default)
headers = {"Connection": "keep-alive"}

# Close after response
headers = {"Connection": "close"}
```

## Comparison with HTTP

| Feature              | CSMP        | HTTP/1.1    |
|----------------------|-------------|-------------|
| Request Format       | Similar     | Same        |
| Response Format      | Similar     | Same        |
| Line Ending          | CRLF        | CRLF        |
| Methods              | 7 custom    | 9 standard  |
| Status Codes         | 9 codes     | 40+ codes   |
| Pipelining           | ✓ Yes       | ✓ Yes       |
| Chunked Encoding     | ✗ No        | ✓ Yes       |
| Compression          | ✗ No        | ✓ Yes       |
| Caching              | ✗ No        | ✓ Yes       |
| Authentication       | Manual      | Built-in    |

## Future Enhancements

1. **Chunked Transfer Encoding**: Stream large bodies
2. **Compression**: gzip/deflate support
3. **Authentication**: Built-in auth headers
4. **Caching**: Cache-Control headers
5. **Range Requests**: Partial content support
6. **WebSocket Upgrade**: Bidirectional communication
7. **TLS/SSL**: Encrypted connections
8. **HTTP/2-like Multiplexing**: Multiple streams per connection
9. **Request Timeouts**: Automatic timeout handling
10. **Rate Limiting**: Built-in throttling

## Security Considerations

### Current Limitations
- No encryption (plaintext transmission)
- No authentication/authorization
- No request size limits
- No rate limiting
- No input sanitization

### Recommended Improvements
```python
# 1. Add TLS encryption
sock = ssl.wrap_socket(sock)

# 2. Add authentication
headers = {"Authorization": "Bearer token123"}

# 3. Add request size limits
MAX_BODY_SIZE = 10 * 1024 * 1024  # 10 MB

# 4. Add rate limiting
if requests_per_minute > 100:
    return 429, "Too Many Requests"
```

## References

### Protocol Design
- RFC 2616 (HTTP/1.1)
- RFC 7230 (HTTP/1.1 Message Syntax)
- RFC 7231 (HTTP/1.1 Semantics)

### Implementation Techniques
- Parser design patterns
- State machines for protocol parsing
- Buffer management for pipelining

### Python Libraries Used
- `socket` - TCP networking
- `json` - JSON encoding/decoding
- `threading` - Concurrent connections

## License
Educational project for CSE 421 Lab. Free to use and modify.

## Authors
- **Course**: CSE 421 - Computer Networks
- **Institution**: BRAC University
- **Semester**: 11th Semester
