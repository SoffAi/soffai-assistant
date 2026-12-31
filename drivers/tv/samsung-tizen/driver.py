import asyncio
import base64
import json
import os
import socket
import ssl
from urllib.request import urlopen
import websockets
from wakeonlan import send_magic_packet

class Driver:
    def __init__(self):
        self.conexiones = {}
        self.turno = asyncio.Lock()
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    def _armar_url(self, ip: str, token: str | None = None) -> str:
        nombre = base64.b64encode(b"SoffAi").decode()
        url = f"wss://{ip}:8002/api/v2/channels/samsung.remote.control?name={nombre}"
        return f"{url}&token={token}" if token else url

    async def _conectar(self, ip: str, token: str | None = None):
        """Abre la conexión y espera a que la TV diga que está lista."""
        ws = await websockets.connect(self._armar_url(ip, token),
                                      ssl=ssl._create_unverified_context())
        evento = json.loads(await asyncio.wait_for(ws.recv(), 30))
        if evento.get("event") != "ms.channel.connect":
            await ws.close()
            raise ConnectionError(f"La TV rechazó la conexión: {evento.get('event')}")
        return ws, evento.get("data", {}).get("token", token)

    async def vincular(self, datos: dict) -> dict:
        ws, token = await self._conectar(datos["ip"])
        await ws.close()
        return {"ip": datos["ip"], "mac": datos["mac"], "token": token}

    async def _vaciar(self, ws):
        """Lee y descarta los avisos de la TV para que la conexión no se atasque."""
        try:
            async for _ in ws:
                pass
        except websockets.ConnectionClosed:
            pass

    async def _enviar_tecla(self, ws, tecla: str):
        mensaje = {
            "method": "ms.remote.control",
            "params": {
                "Cmd": "Click",
                "DataOfCmd": tecla,
                "Option": "false",
                "TypeOfRemote": "SendRemoteKey"
            }
        }
        await ws.send(json.dumps(mensaje))

    def _consultar(self, ip: str) -> str | None:
        """"on", "standby", "" si no lo informa, o None si la TV no contesta."""
        try:
            with urlopen(f"http://{ip}:8001/api/v2/", timeout=2) as r:
                return json.load(r).get("device", {}).get("PowerState", "")
        except (OSError, ValueError):
            return None

    async def estado(self, credenciales: dict) -> bool | None:
        """True encendida, False apagada, None si no se sabe."""
        energia = await asyncio.to_thread(self._consultar, credenciales["ip"])
        return None if energia == "" else energia == "on"

    def _despertar(self, ip: str, mac: str):
        """Wake-on-LAN por la tarjeta de red que está en la misma red que la TV."""
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect((ip, 9))  # no envía nada: solo elige la tarjeta
            local = s.getsockname()[0]
        for destino in (ip.rsplit(".", 1)[0] + ".255", "255.255.255.255"):
            for puerto in (9, 7):
                send_magic_packet(mac, ip_address=destino, port=puerto, interface=local)

    async def _encender(self, credenciales: dict):
        ip = credenciales["ip"]
        self.conexiones.pop(ip, None)  # la conexión anterior ya no sirve
        pulsado = False
        for _ in range(8):
            energia = await asyncio.to_thread(self._consultar, ip)
            if energia == "on":
                return
            if energia is None:  # sin respuesta: despertarla por la red
                await asyncio.to_thread(self._despertar, ip, credenciales["mac"])
            elif not pulsado:  # en reposo: basta la tecla de encendido
                await self._teclas(credenciales, ["KEY_POWER"])
                pulsado = True
            await asyncio.sleep(2)
        raise ConnectionError("La TV no encendió")

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        if accion == "encender":
            async with self.turno:
                await self._encender(credenciales)
            return

        # KEY_POWER alterna: si ya está apagada, enviarla la encendería
        if accion == "apagar" and await self.estado(credenciales) is False:
            return

        if accion == "canal" and valor is not None:
            digitos = self.commands["digitos"]
            teclas = [digitos[c] for c in str(valor) if c in digitos]
            teclas.append(digitos["confirmar"])
        else:
            teclas = [self.commands["acciones"][accion]["tecla"]]

        async with self.turno:  # una orden a la vez
            await self._teclas(credenciales, teclas)

    async def _teclas(self, credenciales: dict, teclas: list):
        ip = credenciales["ip"]
        for tecla in teclas:
            for intento in (1, 2):
                try:
                    if ip not in self.conexiones:
                        ws, _ = await self._conectar(ip, credenciales.get("token"))
                        self.conexiones[ip] = ws
                        asyncio.create_task(self._vaciar(ws))
                    await self._enviar_tecla(self.conexiones[ip], tecla)
                    break
                except websockets.ConnectionClosed:
                    self.conexiones.pop(ip, None)  # se cerró: reconectar
                    if intento == 2:
                        raise
            await asyncio.sleep(0.12)
