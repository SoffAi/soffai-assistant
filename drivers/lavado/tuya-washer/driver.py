import asyncio
import json
import os
import tinytuya

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    def _dispositivo(self, creds: dict):
        return tinytuya.OutletDevice(
            dev_id=creds["device_id"],
            address=creds["ip"],
            local_key=creds["local_key"],
            version=float(creds.get("version", 3.3))
        )

    async def vincular(self, datos: dict) -> dict:
        # cada equipo usa una versión del protocolo: se prueba cuál responde
        for version in (3.3, 3.4, 3.5):
            dev = self._dispositivo({**datos, "version": version})
            dev.set_socketTimeout(3)
            estado = await asyncio.to_thread(dev.status)
            if "Error" not in estado:
                return {"ip": datos["ip"], "device_id": datos["device_id"],
                        "local_key": datos["local_key"], "version": version}
        raise ConnectionError(f"Error Tuya: {estado['Error']}")

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        dev = self._dispositivo(credenciales)

        if accion == "consultar_estado":
            dps = dev.status().get("dps", {})
            return {
                "encendida": dps.get("1"),
                "en_marcha": dps.get("2"),
                "fase": dps.get("3"),
                "ciclo": dps.get("4"),
                "minutos_restantes": dps.get("6")
            }

        cmd = self.commands["acciones"][accion]
        respuesta = dev.set_value(cmd["dp"], cmd["valor"])
        if isinstance(respuesta, dict) and respuesta.get("Error"):
            raise ConnectionError(f"Error Tuya: {respuesta['Error']}")
