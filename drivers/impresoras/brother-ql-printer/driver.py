import json
import os
from brother_ql.conversion import convert
from brother_ql.backends.helpers import send
from brother_ql.raster import BrotherQLRaster
from PIL import Image

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    async def vincular(self, datos: dict) -> dict:
        return {
            "ip": datos["ip"],
            "modelo": datos.get("modelo", "QL-810W"),
            "etiqueta": datos.get("etiqueta", self.commands["etiqueta_defecto"])
        }

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        if accion == "imprimir_archivo" and valor:
            if not isinstance(valor, dict):
                valor = {"ruta_archivo": str(valor).strip().strip('"')}
            imagen = Image.open(valor["ruta_archivo"])
            qlr = BrotherQLRaster(credenciales["modelo"])
            instrucciones = convert(
                qlr=qlr,
                images=[imagen],
                label=valor.get("etiqueta", credenciales["etiqueta"]),
                cut=True
            )
            send(
                instructions=instrucciones,
                printer_identifier=f"tcp://{credenciales['ip']}",
                backend_identifier="network",
                blocking=True
            )
            return {"enviado": True, "archivo": os.path.basename(valor["ruta_archivo"])}

        raise ValueError(f"Acción no soportada en Brother QL: {accion}")
