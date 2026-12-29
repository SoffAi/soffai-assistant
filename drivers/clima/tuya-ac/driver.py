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
        dev = self._dispositivo(datos)
        estado = dev.status()
        if "Error" in estado:
            raise ConnectionError(f"Error Tuya: {estado['Error']}")
        return {
            "ip": datos["ip"],
            "device_id": datos["device_id"],
            "local_key": datos["local_key"]
        }

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        dev = self._dispositivo(credenciales)
        rango = self.commands["rango_temperatura"]
        escala = rango.get("escala", 1)

        if accion == "fijar_temperatura" and valor is not None:
            temp = max(rango["min"], min(rango["max"], int(valor)))
            dev.set_value(rango["dp"], temp * escala)
        elif accion in ("subir_temperatura", "bajar_temperatura"):
            dps = dev.status().get("dps", {})
            actual = int(dps.get(str(rango["dp"]), 22 * escala)) // escala
            nuevo = actual + rango["paso"] if accion == "subir_temperatura" else actual - rango["paso"]
            dev.set_value(rango["dp"], max(rango["min"], min(rango["max"], nuevo)) * escala)
        else:
            cmd = self.commands["acciones"][accion]
            dev.set_value(cmd["dp"], cmd["valor"])
