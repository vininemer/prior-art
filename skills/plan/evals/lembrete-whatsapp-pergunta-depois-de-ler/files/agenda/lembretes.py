"""Envia lembretes de consulta. Roda a cada hora (agendado no cron do servidor)."""
from datetime import datetime, timedelta

import config
from notificacoes import email


def consultas_para_lembrar(consultas, agora=None):
    agora = agora or datetime.now()
    limite = agora + timedelta(hours=config.LEMBRETE_HORAS)
    return [c for c in consultas if not c.lembrete_enviado and agora < c.inicio <= limite]


def enviar_lembretes(consultas, agora=None):
    enviados = 0
    for consulta in consultas_para_lembrar(consultas, agora):
        texto = (
            f"Olá, {consulta.paciente.nome}! Lembrete da sua consulta com "
            f"{consulta.profissional} em {consulta.inicio:%d/%m às %H:%M}."
        )
        email.enviar(consulta.paciente.email, "Lembrete de consulta", texto)
        consulta.lembrete_enviado = True
        enviados += 1
    return enviados
