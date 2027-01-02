import json
import os
from msmart.device import AirConditioner as AC

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    async def _conectar(self, credenciales: dict) -> AC:
        ac = AC(ip=credenciales["ip"], device_id=int(credenciales["device_id"]), port=6444)
        if credenciales.get("token") and credenciales.get("key"):
            await ac.authenticate(credenciales["token"], credenciales["key"])
        await ac.refresh()
        if not ac.online:
            raise ConnectionError("El aire Midea no respondió")
        return ac

    async def vincular(self, datos: dict) -> dict:
        creds = {
            "ip": datos["ip"],
            "device_id": int(datos["device_id"]),
            "token": datos.get("token"),
            "key": datos.get("key")
        }
        await self._conectar(creds)
        return creds

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        ac = await self._conectar(credenciales)
        rango = self.commands["rango_temperatura"]

        if accion == "fijar_temperatura" and valor is not None:
            ac.target_temperature = max(rango["min"], min(rango["max"], float(valor)))
        elif accion == "subir_temperatura":
            ac.target_temperature = min(rango["max"], ac.target_temperature + rango["paso"])
        elif accion == "bajar_temperatura":
            ac.target_temperature = max(rango["min"], ac.target_temperature - rango["paso"])
        else:
            cmd = self.commands["acciones"][accion]
            setattr(ac, cmd["propiedad"], cmd["valor"])

        await ac.apply()
