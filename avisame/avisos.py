"""Lo que devuelve cada revisión."""

from dataclasses import dataclass, field


@dataclass
class Aviso:
    seccion: str
    titulo: str
    detalle: str = ""
    enlace: str = ""


@dataclass
class Resultado:
    avisos: list = field(default_factory=list)
    fallas: dict = field(default_factory=dict)  # fuente → qué pasó
    bien: set = field(default_factory=set)      # fuentes que respondieron

    def sumar(self, otro):
        self.avisos += otro.avisos
        self.fallas |= otro.fallas
        self.bien |= otro.bien
