from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import json
from pymongo import MongoClient
from datetime import datetime, timezone
import socket
import pytz
import csv
import os

# Connexion à MongoDB
mongo = MongoClient("mongodb://localhost:27017/")
db = mongo["chirpstack"]
collection = db["ml_uplinks"]

hostname = socket.gethostname()
local_ip = socket.gethostbyname(hostname)
print(f"[INFO] IP locale détectée : {local_ip}")

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        print("[DEBUG] Requête POST reçue sur", self.path)
        try:
            self.send_response(200)
            self.end_headers()
            query_args = parse_qs(urlparse(self.path).query)
            content_len = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_len)
            print("[DEBUG] Body reçu :", body)
            body_json = json.loads(body)
            print("[DEBUG] body_json reçu pour analyse :", body_json)
            events = query_args.get("event", [])

            # Connexion MongoDB pour frames
            frames_collection = db["lorawan_frames"]

            # Filtrage précis sur m_type pour les LoRaWAN frames
            m_type = body_json.get("m_type")
            if m_type in ["ConfirmedDataUp", "UnconfirmedDataDown"]:
                # On aplatit le payload et on ajoute event_type
                doc_frame = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "event_type": m_type,
                    **body_json
                }
                # Insertion MongoDB
                frames_collection = db["lorawan_frames"]
                frames_collection.insert_one(doc_frame)
                # Écriture dans lorawan_frames.csv
                csv_file = "lorawan_frames.csv"
                fieldnames = list(doc_frame.keys())
                write_header = not os.path.exists(csv_file)
                with open(csv_file, "a", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    if write_header:
                        writer.writeheader()
                    writer.writerow(doc_frame)
                print("[INFO] LoRaWAN frame stockée (MongoDB et CSV) :", doc_frame)
            else:
                # Tous les autres events (up, status, etc.)
                event_type = query_args.get("event", [None])[0] or body_json.get("event") or "event"
                doc_event = {"timestamp": datetime.utcnow().isoformat(), "event_type": event_type, **body_json}
                # Insertion MongoDB (ml_uplinks)
                collection.insert_one(doc_event)
                # Écriture dans ml_uplinks.csv
                csv_file = "ml_uplinks.csv"
                fieldnames = list(doc_event.keys())
                write_header = not os.path.exists(csv_file)
                with open(csv_file, "a", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    if write_header:
                        writer.writeheader()
                    writer.writerow(doc_event)
                print("[INFO] Event stocké (MongoDB et CSV) :", doc_event)

            if all(e == "up" for e in events) and events:
                up = json.loads(body)
                device = up.get("deviceInfo", {})
                rx = up.get("rxInfo", [{}])[0] if up.get("rxInfo") else {}
                location = rx.get("location", {})
                metadata = rx.get("metadata", {})
                txinfo = up.get("txInfo", {})
                lora = txinfo.get("modulation", {}).get("lora", {}) if txinfo.get("modulation") else {}

                utc_time = datetime.strptime(up.get("time"), "%Y-%m-%dT%H:%M:%S.%f%z")
                local_time = utc_time.astimezone()  # convertit en heure locale de la machine
                print("Heure locale :", local_time)

                doc = {
                    "timestamp": datetime.utcnow(),
                    "deduplicationId": up.get("deduplicationId"),
                    "time": up.get("time"),
                    "time_local": local_time.isoformat(),
                    "applicationName": device.get("applicationName"),
                    "deviceName": device.get("deviceName"),
                    "devEui": device.get("devEui"),
                    "devAddr": up.get("devAddr"),
                    "adr": up.get("adr"),
                    "dr": up.get("dr"),
                    "fCnt": up.get("fCnt"),
                    "fPort": up.get("fPort"),
                    "confirmed": up.get("confirmed"),
                    "data": up.get("data"),
                    "gatewayId": rx.get("gatewayId"),
                    "uplinkId": rx.get("uplinkId"),
                    "rssi": rx.get("rssi"),
                    "snr": rx.get("snr"),
                    "channel": rx.get("channel"),
                    "board": rx.get("board"),
                    "crcStatus": metadata.get("crcStatus"),
                    "frequency": txinfo.get("frequency"),
                    # New fields
                    "bandwidth": lora.get("bandwidth"),
                    "spreadingFactor": lora.get("spreadingFactor"),
                    "codeRate": lora.get("codeRate"),
                    "latitude": location.get("latitude"),
                    "longitude": location.get("longitude"),
                    "altitude": location.get("altitude"),
                }
                collection.insert_one(doc)
                print("[INFO] Uplink stocké :", doc)

                # Ajout dans le CSV
                csv_file = "ml_uplinks.csv"
                fieldnames = [
                    "timestamp", "deduplicationId", "time", "time_local", "applicationName", "deviceName", "devEui", "devAddr",
                    "adr", "dr", "fCnt", "fPort", "confirmed", "data", "gatewayId", "uplinkId", "rssi", "snr", "channel", "board",
                    "crcStatus", "frequency",
                    # New fields
                    "bandwidth", "spreadingFactor", "codeRate", "latitude", "longitude", "altitude"
                ]
                write_header = not os.path.exists(csv_file)
                with open(csv_file, "a", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=fieldnames)
                    if write_header:
                        writer.writeheader()
                    # Conversion des valeurs datetime en string pour le CSV
                    doc_csv = doc.copy()
                    doc_csv.pop("_id", None)  # Enlève le champ _id s'il existe
                    if isinstance(doc_csv["timestamp"], datetime):
                        doc_csv["timestamp"] = doc_csv["timestamp"].isoformat()
                    if isinstance(doc_csv["time_local"], datetime):
                        doc_csv["time_local"] = doc_csv["time_local"].isoformat()
                    writer.writerow(doc_csv)
            else:
                print("[INFO] Event non géré ou absent :", query_args)
        except Exception as e:
            print("[ERREUR] Exception dans do_POST :", e)

if __name__ == "__main__":
    print("[INFO] Serveur HTTP démarré sur le port 5001")
    httpd = HTTPServer(("", 5001), Handler)
    httpd.serve_forever()

#https://api.allthingstalk.io/proxy/network/chirpstack 