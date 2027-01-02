import asyncio
import json
import os

class Driver:
    def __init__(self):
        ruta_actual = os.path.dirname(__file__)
        with open(os.path.join(ruta_actual, "commands.json"), "r", encoding="utf-8") as f:
            self.commands = json.load(f)

    async def vincular(self, datos: dict) -> dict:
        ip = datos["ip"]
        puerto = int(datos.get("puerto", self.commands["puerto_defecto"]))
        reader, writer = await asyncio.wait_for(asyncio.open_connection(ip, puerto), timeout=5)
        writer.close()
        await writer.wait_closed()
        return {"ip": ip, "puerto": puerto}

    async def ejecutar(self, credenciales: dict, accion: str, valor=None):
        ip = credenciales["ip"]
        puerto = int(credenciales.get("puerto", 9100))

        if accion == "consultar_estado":
            try:
                reader, writer = await asyncio.wait_for(asyncio.open_connection(ip, puerto), timeout=3)
                writer.close()
                await writer.wait_closed()
                return {"estado": "lista", "puerto": puerto}
            except Exception:
                return {"estado": "desconectada_o_ocupada", "puerto": puerto}

        if accion == "imprimir_archivo" and valor:
            if not isinstance(valor, dict):
                valor = {"ruta_archivo": str(valor).strip().strip('"')}
            ruta_archivo = valor["ruta_archivo"]
            with open(ruta_archivo, "rb") as f:
                datos_doc = f.read()

            reader, writer = await asyncio.wait_for(asyncio.open_connection(ip, puerto), timeout=5)
            writer.write(datos_doc)
            await writer.drain()
            writer.close()
            await writer.wait_closed()
            return {"enviado": True, "archivo": os.path.basename(ruta_archivo)}

        raise ValueError(f"Acción no soportada en impresora RAW: {accion}")
