#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# server.py - Smart Greenhouse Server v6.1
# Простой черно-белый интерфейс без эмодзи

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import sqlite3
from datetime import datetime
import os
from pathlib import Path

# ============================================================
# КОНФИГУРАЦИЯ
# ============================================================

SERVER_HOST = "0.0.0.0"
SERVER_PORT = 8080

DATA_DIR = Path(__file__).parent / "data"
DB_FILE = DATA_DIR / "greenhouse.db"
PHOTO_DIR = DATA_DIR / "photos"
LAST_PHOTO = PHOTO_DIR / "last_photo.jpg"

MAX_CONTENT_LENGTH = 10 * 1024 * 1024
MAX_PHOTO_SIZE = 2 * 1024 * 1024
MAX_COMMAND_QUEUE = 100

# ============================================================
# ВЕБ-ИНТЕРФЕЙС (HTML) - ЧЕРНО-БЕЛЫЙ
# ============================================================

INDEX_HTML = """<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Smart Greenhouse</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: Arial, Helvetica, sans-serif;
            background-color: #ffffff;
            color: #000000;
            padding: 20px;
            line-height: 1.6;
        }
        .container {
            max-width: 1000px;
            margin: 0 auto;
        }
        h1 {
            text-align: center;
            margin-bottom: 30px;
            font-size: 28px;
            border-bottom: 2px solid #000;
            padding-bottom: 15px;
        }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .card {
            border: 1px solid #000;
            padding: 20px;
            background-color: #fff;
        }
        .card-title {
            font-size: 14px;
            color: #666;
            margin-bottom: 10px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        .card-value {
            font-size: 36px;
            font-weight: bold;
            color: #000;
        }
        .card-unit {
            font-size: 16px;
            color: #666;
            font-weight: normal;
        }
        .controls {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 10px;
            margin-top: 15px;
        }
        .btn {
            padding: 12px 20px;
            border: 1px solid #000;
            background-color: #fff;
            color: #000;
            cursor: pointer;
            font-size: 14px;
            font-weight: bold;
            transition: background-color 0.2s;
        }
        .btn:hover {
            background-color: #f0f0f0;
        }
        .btn:active {
            background-color: #e0e0e0;
        }
        .btn-on {
            background-color: #000;
            color: #fff;
        }
        .btn-on:hover {
            background-color: #333;
        }
        .status {
            display: inline-block;
            padding: 4px 12px;
            border: 1px solid #000;
            font-size: 12px;
            font-weight: bold;
            text-transform: uppercase;
        }
        .status-on {
            background-color: #000;
            color: #fff;
        }
        .status-off {
            background-color: #fff;
            color: #000;
        }
        .photo-container {
            text-align: center;
            margin-top: 20px;
            border: 1px solid #000;
            padding: 20px;
        }
        .photo-container img {
            max-width: 100%;
            max-height: 400px;
            border: 1px solid #ccc;
        }
        .slider-container {
            margin-top: 15px;
        }
        .slider {
            width: 100%;
            height: 8px;
            border-radius: 0;
            background: #e0e0e0;
            outline: none;
            -webkit-appearance: none;
        }
        .slider::-webkit-slider-thumb {
            -webkit-appearance: none;
            width: 20px;
            height: 20px;
            border: 1px solid #000;
            background: #000;
            cursor: pointer;
        }
        .last-update {
            text-align: center;
            color: #666;
            margin-top: 20px;
            font-size: 13px;
            border-top: 1px solid #ccc;
            padding-top: 15px;
        }
        .header-info {
            text-align: center;
            margin-bottom: 20px;
            color: #666;
            font-size: 13px;
        }
        .section-title {
            font-size: 18px;
            font-weight: bold;
            margin-bottom: 15px;
            border-left: 4px solid #000;
            padding-left: 10px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Smart Greenhouse</h1>
        <div class="header-info" id="device-info">Device: -- | IP: --</div>
        
        <div class="section-title">Sensors</div>
        <div class="grid">
            <div class="card">
                <div class="card-title">Temperature</div>
                <div class="card-value"><span id="temp">--</span><span class="card-unit"> C</span></div>
            </div>
            
            <div class="card">
                <div class="card-title">Soil Moisture</div>
                <div class="card-value"><span id="soil">--</span><span class="card-unit"> %</span></div>
            </div>
            
            <div class="card">
                <div class="card-title">Light</div>
                <div class="card-value"><span id="light">--</span><span class="card-unit"> %</span></div>
            </div>
            
            <div class="card">
                <div class="card-title">CO2</div>
                <div class="card-value"><span id="co2">--</span><span class="card-unit"> ppm</span></div>
            </div>
        </div>
        
        <div class="section-title">Controls</div>
        <div class="grid">
            <div class="card">
                <div class="card-title">Pump</div>
                <div style="margin: 10px 0;">
                    Status: <span id="pump-status" class="status status-off">OFF</span>
                </div>
                <div class="controls">
                    <button class="btn btn-on" onclick="sendCommand('pump', 'on')">ON</button>
                    <button class="btn" onclick="sendCommand('pump', 'off')">OFF</button>
                    <button class="btn" onclick="sendCommand('pump', 'auto')">AUTO</button>
                </div>
            </div>
            
            <div class="card">
                <div class="card-title">Fan</div>
                <div style="margin: 10px 0;">
                    Status: <span id="fan-status" class="status status-off">OFF</span>
                </div>
                <div class="controls">
                    <button class="btn btn-on" onclick="sendCommand('fan', 'on')">ON</button>
                    <button class="btn" onclick="sendCommand('fan', 'off')">OFF</button>
                    <button class="btn" onclick="sendCommand('fan', 'auto')">AUTO</button>
                </div>
            </div>
            
            <div class="card">
                <div class="card-title">Vent</div>
                <div style="margin: 10px 0;">
                    Opening: <span id="vent-value">0</span>%
                </div>
                <div class="slider-container">
                    <input type="range" min="0" max="100" value="0" class="slider" id="vent-slider" oninput="updateVent(this.value)">
                </div>
            </div>
            
            <div class="card">
                <div class="card-title">Camera</div>
                <div style="margin-top: 15px;">
                    <button class="btn btn-on" onclick="capturePhoto()">Take Photo</button>
                </div>
            </div>
        </div>
        
        <div class="section-title">Photo</div>
        <div class="card photo-container">
            <img id="photo" src="" alt="Camera photo" style="display: none;">
            <p id="photo-status" style="color: #999;">No photo available</p>
        </div>
        
        <div class="last-update">
            Last update: <span id="last-update">--</span>
        </div>
    </div>

    <script>
        const DEVICE = 'pico001';
        
        function updateData() {
            fetch('/api/data')
                .then(r => r.json())
                .then(data => {
                    document.getElementById('temp').textContent = data.temperature?.toFixed(1) || '--';
                    document.getElementById('soil').textContent = data.soil_moisture?.toFixed(1) || '--';
                    document.getElementById('light').textContent = data.light?.toFixed(1) || '--';
                    document.getElementById('co2').textContent = data.co2 || '--';
                    
                    const pumpStatus = document.getElementById('pump-status');
                    if (data.pump === 1) {
                        pumpStatus.textContent = 'ON';
                        pumpStatus.className = 'status status-on';
                    } else {
                        pumpStatus.textContent = 'OFF';
                        pumpStatus.className = 'status status-off';
                    }
                    
                    const fanStatus = document.getElementById('fan-status');
                    if (data.fan === 1) {
                        fanStatus.textContent = 'ON';
                        fanStatus.className = 'status status-on';
                    } else {
                        fanStatus.textContent = 'OFF';
                        fanStatus.className = 'status status-off';
                    }
                    
                    document.getElementById('vent-value').textContent = data.vent || 0;
                    document.getElementById('vent-slider').value = data.vent || 0;
                    
                    document.getElementById('last-update').textContent = new Date().toLocaleTimeString();
                })
                .catch(e => console.error('Update error:', e));
        }
        
        function sendCommand(type, value) {
            const cmd = {};
            cmd[type] = value;
            
            fetch('/api/command/' + DEVICE, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(cmd)
            })
            .then(r => r.json())
            .then(data => {
                console.log('Command sent:', data);
                setTimeout(updateData, 1000);
            })
            .catch(e => console.error('Command error:', e));
        }
        
        function updateVent(value) {
            document.getElementById('vent-value').textContent = value;
            sendCommand('vent', parseInt(value));
        }
        
        function capturePhoto() {
            sendCommand('photo', 'capture');
            document.getElementById('photo-status').textContent = 'Capturing photo...';
            setTimeout(loadPhoto, 5000);
        }
        
        function loadPhoto() {
            const img = document.getElementById('photo');
            img.src = '/api/photo?' + Date.now();
            img.style.display = 'block';
            document.getElementById('photo-status').textContent = '';
        }
        
        setInterval(updateData, 5000);
        updateData();
        loadPhoto();
    </script>
</body>
</html>
"""

# ============================================================
# БАЗА ДАННЫХ
# ============================================================

def init_directories():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)

def init_database():
    conn = sqlite3.connect(str(DB_FILE))
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sensors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device TEXT NOT NULL,
            temperature REAL,
            humidity REAL,
            soil_moisture REAL,
            light REAL,
            co2 INTEGER,
            pump INTEGER,
            fan INTEGER,
            vent INTEGER,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS commands (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device TEXT NOT NULL,
            command TEXT NOT NULL,
            done INTEGER DEFAULT 0,
            created DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()
    print(f"[DB] Database: {DB_FILE}")

def safe_db_query(query, params=(), fetch=False):
    conn = None
    try:
        conn = sqlite3.connect(str(DB_FILE), timeout=10.0)
        cursor = conn.cursor()
        cursor.execute(query, params)
        
        if fetch:
            result = cursor.fetchall()
        else:
            result = cursor.rowcount
            conn.commit()
        
        return result
    except Exception as e:
        print(f"[Error] DB query failed: {e}")
        return None
    finally:
        if conn:
            conn.close()

def save_sensor_data(data):
    query = '''
        INSERT INTO sensors 
        (device, temperature, humidity, soil_moisture, light, co2, pump, fan, vent)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    '''
    params = (
        str(data.get('device', 'unknown'))[:50],
        float(data.get('temperature', 0) or 0),
        float(data.get('humidity', 0) or 0),
        float(data.get('soil_moisture', 0) or 0),
        float(data.get('light', 0) or 0),
        int(data.get('co2', 0) or 0),
        int(data.get('pump', 0) or 0),
        int(data.get('fan', 0) or 0),
        int(data.get('vent', 0) or 0)
    )
    return safe_db_query(query, params) is not None

def get_latest_data():
    result = safe_db_query(
        'SELECT temperature, humidity, soil_moisture, light, co2, pump, fan, vent FROM sensors ORDER BY timestamp DESC LIMIT 1',
        fetch=True
    )
    if result and len(result) > 0:
        row = result[0]
        return {
            'temperature': row[0], 'humidity': row[1], 'soil_moisture': row[2],
            'light': row[3], 'co2': row[4], 'pump': row[5], 'fan': row[6], 'vent': row[7]
        }
    return {}

def add_command(device, command):
    query = "INSERT INTO commands (device, command) VALUES (?, ?)"
    return safe_db_query(query, (str(device)[:50], json.dumps(command))) is not None

def get_pending_commands(device):
    result = safe_db_query(
        'SELECT id, command FROM commands WHERE device=? AND done=0 ORDER BY created ASC LIMIT 10',
        (str(device)[:50],), fetch=True
    )
    commands = []
    if result:
        for row in result:
            try:
                commands.append({'id': row[0], 'command': json.loads(row[1])})
            except:
                pass
    return commands

def mark_command_done(command_id):
    return safe_db_query("UPDATE commands SET done=1 WHERE id=?", (command_id,)) is not None

# ============================================================
# HTTP SERVER
# ============================================================

class GreenhouseHandler(BaseHTTPRequestHandler):
    max_content_length = MAX_CONTENT_LENGTH
    
    def log_message(self, format, *args):
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {format % args}")
    
    def send_json(self, code, data):
        self.send_response(code)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_GET(self):
        path = self.path.split('?')[0].rstrip('/')
        
        if path == '' or path == '/index.html':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(INDEX_HTML.encode('utf-8'))
        
        elif path == '/api/data':
            self.send_json(200, get_latest_data())
        
        elif path == '/api/photo':
            if LAST_PHOTO.exists():
                self.send_response(200)
                self.send_header('Content-Type', 'image/jpeg')
                self.end_headers()
                self.wfile.write(LAST_PHOTO.read_bytes())
            else:
                self.send_json(404, {'error': 'No photo'})
        
        elif path.startswith('/api/commands/'):
            device = path.split('/')[-1]
            self.send_json(200, {'commands': get_pending_commands(device)})
        
        else:
            self.send_json(404, {'error': 'Not found'})
    
    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length > self.max_content_length:
            self.send_json(413, {'error': 'Too large'})
            return
        
        post_data = self.rfile.read(content_length) if content_length > 0 else b''
        path = self.path.split('?')[0].rstrip('/')
        
        try:
            if path == '/api/sensors':
                data = json.loads(post_data.decode('utf-8'))
                if save_sensor_data(data):
                    device = data.get('device', 'unknown')
                    commands = get_pending_commands(device)
                    print(f"  -> T={data.get('temperature', '--')}C, soil={data.get('soil_moisture', '--')}%")
                    self.send_json(200, {'status': 'ok', 'commands': commands})
                else:
                    self.send_json(500, {'error': 'Save failed'})
            
            elif path == '/api/photo':
                jpeg_start = post_data.find(b'\xff\xd8')
                jpeg_end = post_data.find(b'\xff\xd9')
                
                if jpeg_start != -1 and jpeg_end != -1:
                    image = post_data[jpeg_start:jpeg_end+2]
                    LAST_PHOTO.write_bytes(image)
                    print(f"  -> Photo saved: {len(image)} bytes")
                    self.send_json(200, {'status': 'ok', 'size': len(image)})
                else:
                    self.send_json(400, {'error': 'Invalid JPEG'})
            
            elif path.startswith('/api/command/'):
                device = path.split('/')[-1]
                command = json.loads(post_data.decode('utf-8')) if post_data else {}
                if add_command(device, command):
                    print(f"  -> Command for {device}: {command}")
                    self.send_json(200, {'status': 'ok'})
                else:
                    self.send_json(500, {'error': 'Failed'})
            
            elif path.startswith('/api/command_done/'):
                cmd_id = int(path.split('/')[-1])
                mark_command_done(cmd_id)
                self.send_json(200, {'status': 'ok'})
            
            else:
                self.send_json(404, {'error': 'Not found'})
        
        except Exception as e:
            print(f"[Error] {e}")
            self.send_json(500, {'error': str(e)})

# ============================================================
# ЗАПУСК
# ============================================================

if __name__ == "__main__":
    print("\n" + "="*50)
    print("   SMART GREENHOUSE SERVER v6.1")
    print("="*50 + "\n")
    
    init_directories()
    init_database()
    
    print(f"\n[OK] Server running: http://localhost:{SERVER_PORT}")
    print(f"[OK] Open in browser: http://<your-ip>:{SERVER_PORT}")
    print("\nPress Ctrl+C to stop\n")
    
    try:
        server = HTTPServer((SERVER_HOST, SERVER_PORT), GreenhouseHandler)
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n[OK] Server stopped")
    except Exception as e:
        print(f"\n[Error] {e}")