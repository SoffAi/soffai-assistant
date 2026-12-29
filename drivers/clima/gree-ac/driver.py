import json
import os
from greeclimate.device import Device, DeviceInfo

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    async def vincular(self, datos: dict) -> dict:
        info = DeviceInfo(datos["ip"], 7000, datos["mac"], datos.get("nombre", "GreeAC"))
        device = Device(info)
        await device.bind()
        return {"ip": datos["ip"], "mac": datos["mac"], "key": device.device_key}

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        info = DeviceInfo(credenciales["ip"], 7000, credenciales["mac"], "GreeAC")
        device = Device(info)
        device.device_key = credenciales["key"]
        await device.update_state()

        rango = self.commands["rango_temperatura"]
        if accion == "fijar_temperatura" and valor is not None:
            device.target_temperature = max(rango["min"], min(rango["max"], int(valor)))
        elif accion == "subir_temperatura":
            device.target_temperature = min(rango["max"], device.target_temperature + rango["paso"])
        elif accion == "bajar_temperatura":
            device.target_temperature = max(rango["min"], device.target_temperature - rango["paso"])
        else:
            cmd = self.commands["acciones"][accion]
            setattr(device, cmd["propiedad"], cmd["valor"])

        await device.push_state_update()
