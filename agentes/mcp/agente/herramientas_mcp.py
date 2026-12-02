"""Adapter (patrón del Lab 07): un servidor MCP con la MISMA interfaz que las herramientas locales del Lab 10.

El núcleo ReAct, el contrato y la política del Lab 10 no cambian: usan `catalogo()` y una función por
herramienta. El adaptador mantiene una conexión abierta con el servidor (cliente MCP) en un hilo propio, porque
el núcleo del agente es síncrono y el cliente MCP es asíncrono.
"""
import asyncio
import json
import threading

from mcp import Client


class HerramientasMCP:
    def __init__(self, destino, exponer_recursos: bool = True, espera: float = 60.0):
        """`destino`: StdioServerParameters (servidor por stdio) o un MCPServer (en el mismo proceso, para pruebas)."""
        self._destino, self._exponer_recursos, self._espera = destino, exponer_recursos, espera
        self._tools: dict = {}
        self._cliente = None
        self._fallo: BaseException | None = None
        self._listo = threading.Event()
        self._bucle = asyncio.new_event_loop()
        self._hilo = threading.Thread(target=self._bucle.run_forever, daemon=True)

    # ------------------------------------------------------------ ciclo de vida
    def abrir(self) -> "HerramientasMCP":
        self._hilo.start()
        self._tarea = asyncio.run_coroutine_threadsafe(self._servicio(), self._bucle)
        if not self._listo.wait(self._espera):
            raise TimeoutError("El servidor MCP no respondió a tiempo")
        if self._fallo:
            raise self._fallo
        return self

    async def _servicio(self) -> None:
        # El cliente se abre y se cierra en la MISMA tarea (lo exige anyio, que usa el SDK).
        self._cerrar = asyncio.Event()
        try:
            async with Client(self._destino) as cliente:
                self._cliente = cliente
                self._tools = {t.name: t for t in (await cliente.list_tools()).tools}
                self._listo.set()
                await self._cerrar.wait()
        except BaseException as e:          # noqa: BLE001 — se informa a quien llamó a abrir()
            self._fallo = e
            self._listo.set()

    def cerrar(self) -> None:
        if self._hilo.is_alive():
            self._bucle.call_soon_threadsafe(self._cerrar.set)
            try:
                self._tarea.result(self._espera)
            finally:
                self._bucle.call_soon_threadsafe(self._bucle.stop)
                self._hilo.join(self._espera)

    def __enter__(self) -> "HerramientasMCP":
        return self.abrir()

    def __exit__(self, *excepcion) -> None:
        self.cerrar()

    def _llamar(self, corrutina):
        return asyncio.run_coroutine_threadsafe(corrutina, self._bucle).result(self._espera)

    # ------------------------------------------------------------ interfaz de las herramientas del Lab 10
    def catalogo(self) -> dict:
        cat = {n: f"{' '.join(t.description.split())} Parámetros: {json.dumps(t.input_schema.get('properties', {}), ensure_ascii=False)}"
               for n, t in self._tools.items()}
        if self._exponer_recursos:                    # decisión del HOST: los recursos los controla la aplicación
            cat["leer_recurso"] = ("Lee un recurso MCP por URI (por ejemplo votoepis://reglamento o votoepis://adr/002). "
                                   "Parámetros: uri")
        return cat

    def herramientas_de_escritura(self) -> set:
        """Las anotaciones son PISTAS del servidor, no garantías: úselas solo con servidores de confianza."""
        return {n for n, t in self._tools.items() if not (t.annotations and t.annotations.read_only_hint)}

    def leer_recurso(self, uri: str) -> str:
        try:
            r = self._llamar(self._cliente.read_resource(uri))
        except Exception as e:                        # un URI inválido llega al agente como observación, no lo detiene
            return f"ERROR: {type(e).__name__}: {e}"
        return "\n".join(getattr(c, "text", "") for c in r.contents)

    def __getattr__(self, nombre):
        if nombre.startswith("_") or nombre not in self.__dict__.get("_tools", {}):
            raise AttributeError(nombre)

        def invocar(**args):
            r = self._llamar(self._cliente.call_tool(nombre, args))
            return ("ERROR: " if r.is_error else "") + self._cuerpo(r)
        return invocar

    @staticmethod
    def _cuerpo(r) -> str:
        sc = r.structured_content
        if sc is not None:
            if isinstance(sc, dict) and set(sc) == {"result"}:      # resultado simple envuelto por el SDK
                return sc["result"] if isinstance(sc["result"], str) else json.dumps(sc["result"], ensure_ascii=False)
            return json.dumps(sc, ensure_ascii=False)
        return " ".join(getattr(c, "text", "") for c in r.content)
