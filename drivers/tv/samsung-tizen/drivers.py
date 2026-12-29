import base64
import json
import os
import ssl
import websockets
from wakeonlan import send_magic_packet

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    async def vincular(self, datos: dict) -> dict:
        ip = datos["ip"]
        mac = datos["mac"]
        app_b64 = base64.b64encode(b"MiDomotica").decode()
        url = f"wss://{ip}:8002/api/v2/channels/samsung.remote.control?name={app_b64}"
        ssl_ctx = ssl._create_unverified_context()

        async with websockets.connect(url, ssl=ssl_ctx) as ws:
            respuesta = json.loads(await ws.recv())
            token = respuesta.get("data", {}).get("token")
            return {"ip": ip, "mac": mac, "token": token}

    async def ejecutar(self, credenciales: dict, accion: str):
        cmd = self.commands[accion]

        if cmd["protocolo"] == "wol":
            send_magic_packet(credenciales["mac"])
            return

        app_b64 = base64.b64encode(b"MiDomotica").decode()
        url = (
            f"wss://{credenciales['ip']}:8002/api/v2/channels/samsung.remote.control"
            f"?name={app_b64}&token={credenciales['token']}"
        )
        ssl_ctx = ssl._create_unverified_context()

        async with websockets.connect(url, ssl=ssl_ctx) as ws:
            mensaje = {
                "method": "ms.remote.control",
                "params": {
                    "Cmd": "Click",
                    "DataOfCmd": cmd["tecla"],
                    "Option": "false",
                    "TypeOfRemote": "SendRemoteKey"
                }
            }
            await ws.send(json.dumps(mensaje))
