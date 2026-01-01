#!/usr/bin/env python3
import os
import json
import subprocess
import threading
import time
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote
import gzip
import shutil

# Use absolute paths to avoid working directory issues
script_dir = os.path.dirname(os.path.abspath(__file__))
MAPS_DIR = os.path.join(script_dir, "local-maps")
REQUESTS_DIR = os.path.join(script_dir, "local-requests")

class MapRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        
        # Test endpoint
        if path == "/api/test":
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({"status": "ok", "message": "Backend server is running"}).encode())
            return
        
        # Handle map creation request (GET for compatibility)
        if path == "/api/submit":
            print(f"Received GET request to /api/submit")
            query = parse_qs(parsed.query)
            if 'message' in query:
                try:
                    msg = json.loads(unquote(query['message'][0]))
                    request_id = msg['requestId']
                    print(f"Processing map request: {request_id}")
                    
                    # Sanitize request_id for filesystem (replace / with _)
                    safe_request_id = request_id.replace('/', '_')
                    
                    # Write request to file
                    os.makedirs(REQUESTS_DIR, exist_ok=True)
                    with open(f"{REQUESTS_DIR}/{safe_request_id}.json", 'w') as f:
                        json.dump(msg, f)
                    
                    # Start processing in background
                    thread = threading.Thread(target=process_map, args=(msg,))
                    thread.daemon = True
                    thread.start()
                    
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(json.dumps({"status": "queued", "requestId": request_id}).encode())
                    print(f"Queued request {request_id}")
                except Exception as e:
                    print(f"Error processing request: {e}")
                    import traceback
                    traceback.print_exc()
                    self.send_response(500)
                    self.send_header('Content-Type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": str(e)}).encode())
                return
            else:
                print(f"GET /api/submit called but no 'message' parameter found")
                print(f"Query params: {query}")
        
        # Handle progress/status check
        if path.startswith("/api/status/"):
            request_id = path.replace("/api/status/", "")
            safe_request_id = request_id.replace('/', '_')
            status_file = f"{MAPS_DIR}/{safe_request_id}/status.json"
            
            if os.path.exists(status_file):
                with open(status_file, 'r') as f:
                    status = json.load(f)
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps(status).encode())
            else:
                self.send_response(404)
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
            return
        
        # Handle file downloads
        if path.startswith("/map/"):
            # Handle info.json requests
            if path.endswith('.json') and '/info/' in path:
                request_id = path.split('/info/')[1].replace('.json', '')
                safe_request_id = request_id.replace('/', '_')
                file_path = f"{MAPS_DIR}/{safe_request_id}/info.json"
            elif path.endswith('.json'):
                # Old format: /map/{id}/info.json
                parts = path.split('/')
                if len(parts) >= 4 and parts[-1] == 'info.json':
                    request_id = parts[2]
                    safe_request_id = request_id.replace('/', '_')
                    file_path = f"{MAPS_DIR}/{safe_request_id}/info.json"
                else:
                    file_path = MAPS_DIR + path
            else:
                # Extract request ID from path
                # Format: /map/data/{requestId}/{filename}.stl or /map/{requestId}/map.stl
                if '/data/' in path:
                    # URL decode the path first
                    decoded_path = unquote(path)
                    # Extract request ID and filename
                    # Path format: /map/data/{requestId}/{filename}.stl
                    data_part = decoded_path.split('/data/')[1]
                    if '/' in data_part:
                        # Has both request ID and filename: /map/data/{requestId}/{filename}.stl
                        parts = data_part.split('/')
                        request_id = '/'.join(parts[:-1])  # Everything except the filename
                        safe_request_id = request_id.replace('/', '_')
                        filename = parts[-1]
                        # If filename doesn't match known files, default to map.stl
                        if filename not in ['map.stl', 'map-ways.stl', 'map-rest.stl']:
                            filename = 'map.stl'
                        file_path = f"{MAPS_DIR}/{safe_request_id}/{filename}"
                    else:
                        # Old format: /map/data/{requestId}.stl
                        request_id = data_part.rsplit('.', 1)[0]
                        safe_request_id = request_id.replace('/', '_')
                        file_path = f"{MAPS_DIR}/{safe_request_id}/map.stl"
                else:
                    parts = path.split('/')
                    if len(parts) >= 3:
                        request_id = parts[2]
                        safe_request_id = request_id.replace('/', '_')
                        filename = parts[-1] if len(parts) > 3 else 'map.stl'
                        file_path = f"{MAPS_DIR}/{safe_request_id}/{filename}"
                    else:
                        file_path = MAPS_DIR + path
            
            # Check for gzipped version first
            if os.path.exists(file_path + '.gz'):
                file_path = file_path + '.gz'
            
            if os.path.exists(file_path):
                self.send_response(200)
                if file_path.endswith('.stl') or file_path.endswith('.stl.gz'):
                    self.send_header('Content-Type', 'application/sla')
                    if file_path.endswith('.gz'):
                        self.send_header('Content-Encoding', 'gzip')
                elif file_path.endswith('.svg'):
                    self.send_header('Content-Type', 'image/svg+xml')
                elif file_path.endswith('.pdf'):
                    self.send_header('Content-Type', 'application/pdf')
                elif file_path.endswith('.json'):
                    self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                
                with open(file_path, 'rb') as f:
                    shutil.copyfileobj(f, self.wfile)
            else:
                self.send_response(404)
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
            return
        
        self.send_response(404)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
    
    def do_POST(self):
        if self.path == "/api/submit":
            print(f"\n[{self.log_date_time_string()}] Received POST request to /api/submit")
            import sys
            sys.stdout.flush()
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length).decode('utf-8')
            print(f"Request body: {body[:200]}...")  # Print first 200 chars
            sys.stdout.flush()
            try:
                msg = json.loads(body)
                request_id = msg['requestId']
                print(f"Processing map request: {request_id}")
                
                # Sanitize request_id for filesystem (replace / with _)
                safe_request_id = request_id.replace('/', '_')
                
                os.makedirs(REQUESTS_DIR, exist_ok=True)
                with open(f"{REQUESTS_DIR}/{safe_request_id}.json", 'w') as f:
                    json.dump(msg, f)
                
                thread = threading.Thread(target=process_map, args=(msg,))
                thread.daemon = True
                thread.start()
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "queued", "requestId": request_id}).encode())
                print(f"Queued request {request_id}")
            except Exception as e:
                print(f"Error processing POST request: {e}")
                import traceback
                traceback.print_exc()
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
            return
        
        self.send_response(404)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
    
    def do_OPTIONS(self):
        # Handle CORS preflight requests
        print(f"Received OPTIONS request for {self.path}")
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, HEAD, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_HEAD(self):
        # Handle HEAD requests for progress polling and file existence checks
        parsed = urlparse(self.path)
        path = parsed.path
        
        if path.startswith("/map/data/"):
            # URL decode the path first
            decoded_path = unquote(path)
            # Extract request ID and filename
            data_part = decoded_path.split('/data/')[1]
            if '/' in data_part:
                # Has both request ID and filename: /map/data/{requestId}/{filename}.stl
                parts = data_part.split('/')
                request_id = '/'.join(parts[:-1])  # Everything except the filename
                safe_request_id = request_id.replace('/', '_')
                filename = parts[-1]
                # If filename doesn't match known files, default to map.stl
                if filename not in ['map.stl', 'map-ways.stl', 'map-rest.stl']:
                    filename = 'map.stl'
                file_path = f"{MAPS_DIR}/{safe_request_id}/{filename}"
                # Check for gzipped version first
                if os.path.exists(file_path + '.gz'):
                    file_path = file_path + '.gz'
                
                if os.path.exists(file_path):
                    # File exists - check status
                    status_file = f"{MAPS_DIR}/{safe_request_id}/status.json"
                    if os.path.exists(status_file):
                        with open(status_file, 'r') as f:
                            status = json.load(f)
                        
                        if status.get('error'):
                            self.send_response(200)
                            self.send_header('x-amz-meta-error-msg', status['error'])
                            self.send_header('Access-Control-Allow-Origin', '*')
                            self.end_headers()
                        elif status.get('completed'):
                            self.send_response(200)
                            self.send_header('Access-Control-Allow-Origin', '*')
                            self.end_headers()
                        else:
                            # Still processing
                            self.send_response(200)
                            if status.get('stage'):
                                self.send_header('x-amz-meta-processing-stage', status['stage'])
                            self.send_header('Access-Control-Allow-Origin', '*')
                            self.end_headers()
                    else:
                        # File exists but no status file - assume completed
                        self.send_response(200)
                        self.send_header('Access-Control-Allow-Origin', '*')
                        self.end_headers()
                else:
                    # File doesn't exist - check status
                    status_file = f"{MAPS_DIR}/{safe_request_id}/status.json"
                    if os.path.exists(status_file):
                        with open(status_file, 'r') as f:
                            status = json.load(f)
                        
                        if status.get('error'):
                            self.send_response(200)
                            self.send_header('x-amz-meta-error-msg', status['error'])
                            self.send_header('Access-Control-Allow-Origin', '*')
                            self.end_headers()
                        elif status.get('stage'):
                            self.send_response(200)
                            self.send_header('x-amz-meta-processing-stage', status['stage'])
                            self.send_header('Access-Control-Allow-Origin', '*')
                            self.end_headers()
                        else:
                            self.send_response(404)
                            self.send_header('Access-Control-Allow-Origin', '*')
                            self.end_headers()
                    else:
                        self.send_response(404)
                        self.send_header('Access-Control-Allow-Origin', '*')
                        self.end_headers()
            else:
                # Old format: /map/data/{requestId}.stl
                request_id = data_part.rsplit('.', 1)[0]
                safe_request_id = request_id.replace('/', '_')
                status_file = f"{MAPS_DIR}/{safe_request_id}/status.json"
                
                if os.path.exists(status_file):
                    with open(status_file, 'r') as f:
                        status = json.load(f)
                    
                    if status.get('error'):
                        self.send_response(200)
                        self.send_header('x-amz-meta-error-msg', status['error'])
                        self.send_header('Access-Control-Allow-Origin', '*')
                        self.end_headers()
                    elif status.get('stage'):
                        self.send_response(200)
                        self.send_header('x-amz-meta-processing-stage', status['stage'])
                        self.send_header('Access-Control-Allow-Origin', '*')
                        self.end_headers()
                    elif status.get('completed'):
                        self.send_response(200)
                        self.send_header('Access-Control-Allow-Origin', '*')
                        self.end_headers()
                    else:
                        self.send_response(404)
                        self.send_header('Access-Control-Allow-Origin', '*')
                        self.end_headers()
                else:
                    self.send_response(404)
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
            return
        
        self.send_response(404)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
    
    def log_message(self, format, *args):
        # Log all requests for debugging
        print(f"[{self.log_date_time_string()}] {format % args}")

def update_status(request_id, stage=None, error=None, completed=False):
    os.makedirs(f"{MAPS_DIR}/{request_id}", exist_ok=True)
    status = {"stage": stage, "error": error, "completed": completed}
    with open(f"{MAPS_DIR}/{request_id}/status.json", 'w') as f:
        json.dump(status, f)

def process_map(msg):
    request_id = msg['requestId']
    # Sanitize request_id for filesystem (replace / with _)
    safe_request_id = request_id.replace('/', '_')
    work_dir = f"{MAPS_DIR}/{safe_request_id}"
    os.makedirs(work_dir, exist_ok=True)
    
    try:
        update_status(safe_request_id, stage="reading_osm")
        print(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] Processing map request: {request_id}")
        print(f"Stage: reading_osm")
        import sys
        sys.stdout.flush()
        
        # Download OSM data
        eff_area = msg['effectiveArea']
        bbox = f"{eff_area['lonMin']},{eff_area['latMin']},{eff_area['lonMax']},{eff_area['latMax']}"
        
        import urllib.request
        import re
        
        # Try multiple OSM sources
        attempts = [
            f"http://www.overpass-api.de/api/xapi?map?bbox={bbox}",
            f"http://overpass.osm.rambler.ru/cgi/xapi?map?bbox={bbox}",
            f"http://api.openstreetmap.org/api/0.6/map?bbox={bbox}",
        ]
        
        osm_data = None
        for url in attempts:
            try:
                print(f"Trying to download OSM from {url}")
                sys.stdout.flush()
                osm_data = urllib.request.urlopen(url, timeout=60).read().decode('utf8')
                print(f"Successfully downloaded OSM data")
                sys.stdout.flush()
                break
            except Exception as e:
                print(f"Failed to download from {url}: {e}")
                sys.stdout.flush()
                continue
        
        if not osm_data:
            raise Exception("Could not download OSM data from any source")
        
        osm_path = f"{work_dir}/map.osm"
        with open(osm_path, 'w', encoding='utf-8') as f:
            # Add bounds if using overpass API
            if 'overpass' in attempts[0] or 'rambler' in attempts[0]:
                bounds = f'  <bounds minlat="{eff_area["latMin"]}" minlon="{eff_area["lonMin"]}" maxlat="{eff_area["latMax"]}" maxlon="{eff_area["lonMax"]}"/>'
                osm_data = re.sub(r'<meta [^>]+>\n', r'\g<0>' + bounds, osm_data, count=1)
            f.write(osm_data)
        
        update_status(safe_request_id, stage="converting")
        print(f"Stage: converting")
        import sys
        sys.stdout.flush()
        
        # Run conversion - use relative path to converter
        script_dir = os.path.dirname(os.path.abspath(__file__))
        converter_path = os.path.join(script_dir, "converter", "osm-to-tactile.py")
        
        # Use appropriate Python executable (python3 on Unix, python on Windows)
        import sys
        python_exe = sys.executable  # Use the same Python that's running this script
        cmd = [
            python_exe,
            converter_path,
            '--scale', str(msg['scale']),
            '--diameter', str(msg['diameter']),
            '--size', str(msg['size']),
        ]
        if msg.get('noBorders'):
            cmd.append('--no-borders')
        if msg.get('excludeBuildings'):
            cmd.append('--exclude-buildings')
        
        if 'marker1' in msg:
            eff_area = msg['effectiveArea']
            marker1x = (msg['marker1']['lon'] - eff_area['lonMin']) / (eff_area['lonMax'] - eff_area['lonMin'])
            marker1y = (msg['marker1']['lat'] - eff_area['latMin']) / (eff_area['latMax'] - eff_area['latMin'])
            if 0.04 < marker1x < 0.96 and 0.04 < marker1y < 0.96:
                marker_json = json.dumps({'x': marker1x, 'y': marker1y})
                cmd.extend(['--marker1', marker_json])
        
        # Use relative path since we're running from work_dir
        osm_filename = os.path.basename(osm_path)
        cmd.append(osm_filename)
        
        print(f"Running conversion: {' '.join(cmd)}")
        print(f"Working directory: {work_dir}")
        sys.stdout.flush()
        subprocess.check_call(cmd, cwd=work_dir)
        
        # Compress STL files
        for stl_file in ['map.stl', 'map-ways.stl', 'map-rest.stl']:
            stl_path = f"{work_dir}/{stl_file}"
            if os.path.exists(stl_path):
                with open(stl_path, 'rb') as f_in:
                    with open(f"{stl_path}.gz", 'wb') as f_out:
                        f_out.write(gzip.compress(f_in.read(), compresslevel=5))
        
        # Create info.json file
        if os.path.exists(f"{work_dir}/map-meta.json"):
            with open(f"{work_dir}/map-meta.json", 'r') as f:
                meta = json.load(f)
            info = {**msg, **meta}
            with open(f"{work_dir}/info.json", 'w') as f:
                json.dump(info, f)
        
        # Also create PDF if SVG exists (optional, requires cairosvg)
        if os.path.exists(f"{work_dir}/map.svg"):
            try:
                import cairosvg
                pdf_data = cairosvg.svg2pdf(url=f"{work_dir}/map.svg")
                with open(f"{work_dir}/map.pdf", 'wb') as f:
                    f.write(pdf_data)
            except Exception as e:
                print(f"Could not create PDF: {e}")
        
        update_status(safe_request_id, completed=True)
        print(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] Map {request_id} processed successfully")
        import sys
        sys.stdout.flush()
        
    except Exception as e:
        import traceback
        error_msg = str(e)
        print(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] ERROR processing {request_id}: {error_msg}")
        print(traceback.format_exc())
        import sys
        sys.stdout.flush()
        update_status(safe_request_id, error=error_msg)

if __name__ == "__main__":
    import sys
    import socket
    
    os.makedirs(MAPS_DIR, exist_ok=True)
    os.makedirs(REQUESTS_DIR, exist_ok=True)
    
    port = 8080
    kill_existing = False
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--kill':
            kill_existing = True
            if len(sys.argv) > 2:
                try:
                    port = int(sys.argv[2])
                except ValueError:
                    print(f"Invalid port number: {sys.argv[2]}")
                    sys.exit(1)
        else:
            try:
                port = int(sys.argv[1])
            except ValueError:
                print(f"Invalid port number: {sys.argv[1]}")
                sys.exit(1)
    
    # Check if port is available
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(('localhost', port))
        sock.close()
    except OSError as e:
        if e.errno == 98:  # Address already in use
            if kill_existing:
                # Try to kill the process using the port
                import subprocess
                try:
                    # Find process using the port
                    result = subprocess.run(['lsof', '-ti', f':{port}'], 
                                          capture_output=True, text=True)
                    if result.returncode == 0 and result.stdout.strip():
                        pids = result.stdout.strip().split('\n')
                        print(f"Killing process(es) using port {port}: {', '.join(pids)}")
                        for pid in pids:
                            try:
                                subprocess.run(['kill', '-9', pid], check=True)
                            except subprocess.CalledProcessError:
                                pass
                        # Wait a moment for port to be released
                        import time
                        time.sleep(1)
                        # Try binding again
                        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        try:
                            sock.bind(('localhost', port))
                            sock.close()
                            print(f"Port {port} is now available")
                        except OSError:
                            print(f"Failed to free port {port}")
                            sys.exit(1)
                    else:
                        # Try alternative method with fuser
                        try:
                            subprocess.run(['fuser', '-k', f'{port}/tcp'], 
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2)
                        except (FileNotFoundError, subprocess.TimeoutExpired):
                            pass
                        
                        # Also try pkill for python processes on this port
                        try:
                            subprocess.run(['pkill', '-f', f'server.py.*{port}'], 
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2)
                        except (FileNotFoundError, subprocess.TimeoutExpired):
                            pass
                        
                        import time
                        time.sleep(2)
                        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        try:
                            sock.bind(('localhost', port))
                            sock.close()
                            print(f"Port {port} is now available")
                        except OSError:
                            print(f"Failed to free port {port}")
                            sys.exit(1)
                except FileNotFoundError:
                    # lsof/fuser not available, try pkill for python processes
                    print(f"Warning: Could not find process using port {port}")
                    print(f"Try manually: pkill -f server.py")
                    sys.exit(1)
            else:
                print(f"Error: Port {port} is already in use.")
                print(f"Either stop the process using port {port}, or run with --kill flag:")
                print(f"  python3 server.py --kill {port}")
                sys.exit(1)
        else:
            raise
    
    server = HTTPServer(('localhost', port), MapRequestHandler)
    print(f"Local map server running on http://localhost:{port}")
    print("Press Ctrl+C to stop")
    print("=" * 50)
    import sys
    sys.stdout.flush()  # Ensure startup message is visible
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.shutdown()

