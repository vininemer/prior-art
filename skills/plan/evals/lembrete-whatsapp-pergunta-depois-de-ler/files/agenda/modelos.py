from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Paciente:
    nome: str
    email: str
    telefone: Optional[str] = None  # celular com DDD, ex.: "11987654321"; opcional no cadastro


@dataclass
class Consulta:
    id: int
    paciente: Paciente
    inicio: datetime
    profissional: str
    lembrete_enviado: bool = False
