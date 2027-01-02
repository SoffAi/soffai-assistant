import asyncio
import json
import os


def _comandos() -> dict:
    with open(os.path.join(os.path.dirname(__file__), "commands.json"), "r", encoding="utf-8") as f:
        return json.load(f)

from greeclimate.cipher import CipherV1, CipherV2
from greeclimate.device import Device, DeviceInfo

CIFRADOS = {"1": CipherV1, "2": CipherV2}


class Driver:
    def __init__(self):
        self.commands = _comandos()
        self.turno = asyncio.Lock()

    def _equipo(self, cred: dict) -> Device:
        mac = cred["mac"].replace(":", "").replace("-", "").lower()
        return Device(DeviceInfo(cred["ip"], 7000, mac, "GreeAC"))

    async def vincular(self, datos: dict) -> dict:
        equipo = self._equipo(datos)
        await equipo.bind()
        version = "2" if isinstance(equipo.device_cipher, CipherV2) else "1"
        return {"ip": datos["ip"], "mac": datos["mac"], "key": equipo.device_cipher.key, "cifrado": version}

    async def _leer(self, cred: dict) -> Device:
        equipo = self._equipo(cred)
        await equipo.bind(cred["key"], cipher=CIFRADOS[cred.get("cifrado", "1")]())
        # con la clave guardada hay que abrir la conexión a mano
        loop = asyncio.get_running_loop()
        await loop.create_datagram_endpoint(lambda: equipo, remote_addr=(cred["ip"], 7000))
        await equipo.update_state()
        for _ in range(50):  # la respuesta llega después
            if equipo.power is not None and equipo.mode is not None:
                return equipo
            await asyncio.sleep(0.1)
        raise ConnectionError("El aire Gree no respondió")

    async def estado(self, credenciales: dict) -> bool | None:
        async with self.turno:
            equipo = await self._leer(credenciales)
            return equipo.power

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        rango = self.commands["rango_temperatura"]
        async with self.turno:
            equipo = await self._leer(credenciales)
            if accion in ("fijar_temperatura", "subir_temperatura", "bajar_temperatura"):
                if accion == "fijar_temperatura":
                    temp = int(valor)
                else:
                    paso = rango["paso"] if accion == "subir_temperatura" else -rango["paso"]
                    temp = int(equipo.target_temperature) + paso
                equipo.target_temperature = max(rango["min"], min(rango["max"], temp))
            else:
                c = self.commands["acciones"][accion]
                setattr(equipo, c["propiedad"], c["valor"])
            await equipo.push_state_update()
