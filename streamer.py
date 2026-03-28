import asyncio
import json
import websockets
import os
from datetime import datetime

# Configuration
SYMBOL = "btcusdt"
# Multiplex Stream: Trade data + Top 20 levels of the Order Book
STREAM_URL = f"wss://stream.binance.com:9443/stream?streams={SYMBOL}@trade/{SYMBOL}@depth20"
RAW_DATA_DIR = "data/raw"

class BinanceStreamer:
    def __init__(self, record=True):
        self.record = record
        self.is_running = False
        # Create directory if it doesn't exist
        if not os.path.exists(RAW_DATA_DIR):
            os.makedirs(RAW_DATA_DIR)
            
    async def connect(self):
        """Connects to Binance and listens for messages."""
        async with websockets.connect(STREAM_URL) as websocket:
            print(f"--- [STREAMER] Connected to {SYMBOL} Multiplex Stream ---")
            self.is_running = True
            
            # Create a filename based on current timestamp for 'Replay Mode'
            filename = f"{RAW_DATA_DIR}/stream_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jsonl"
            
            try:
                while self.is_running:
                    message = await websocket.recv()
                    data = json.loads(message)
                    
                    # 1. Log to console for visibility (minimal info)
                    stream_type = data['stream'].split('@')[1]
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] Received: {stream_type}", end='\r')

                    # 2. Record to file (JSON Lines format)
                    if self.record:
                        with open(filename, 'a') as f:
                            f.write(json.dumps(data) + '\n')
                            
            except websockets.exceptions.ConnectionClosed:
                print("\n--- [STREAMER] Connection closed ---")
            except Exception as e:
                print(f"\n--- [STREAMER] Error: {e} ---")
            finally:
                self.is_running = False

    def stop(self):
        self.is_running = False

if __name__ == "__main__":
    streamer = BinanceStreamer(record=True)
    print("Starting Streamer... Press Ctrl+C to stop.")
    try:
        asyncio.run(streamer.connect())
    except KeyboardInterrupt:
        print("\nStreamer stopped by user.")