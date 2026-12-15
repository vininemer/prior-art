import unittest
from datetime import datetime, timedelta
from unittest import mock

from agenda.lembretes import enviar_lembretes
from agenda.modelos import Consulta, Paciente


class EnviarLembretes(unittest.TestCase):
    def test_envia_so_para_quem_esta_nas_proximas_24h(self):
        agora = datetime(2026, 12, 14, 9, 0)
        p = Paciente("Ana", "ana@example.com")
        perto = Consulta(1, p, agora + timedelta(hours=5), "Dra. Lima")
        longe = Consulta(2, p, agora + timedelta(hours=30), "Dra. Lima")
        with mock.patch("notificacoes.email.enviar") as enviar:
            self.assertEqual(enviar_lembretes([perto, longe], agora), 1)
        enviar.assert_called_once()
        self.assertTrue(perto.lembrete_enviado)
        self.assertFalse(longe.lembrete_enviado)
