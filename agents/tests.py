from unittest.mock import patch

import httpx
from django.test import SimpleTestCase

from .services.ai_service import AIUnavailable, call_ollama, call_ollama_json


class NoInventedResultsTests(SimpleTestCase):
    def test_offline_model_raises(self):
        with patch('httpx.post', side_effect=httpx.ConnectError('down')):
            with self.assertRaises(AIUnavailable):
                call_ollama('Score this lead')

    def test_unusable_answer_raises(self):
        with patch('agents.services.ai_service.call_ollama', return_value='no json here'):
            with self.assertRaises(AIUnavailable):
                call_ollama_json('Score this lead')
