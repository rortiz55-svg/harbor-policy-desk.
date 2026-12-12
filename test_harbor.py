"""Offline integration checks using deterministic fake API responses."""
import unittest
from unittest.mock import MagicMock, patch
from types import SimpleNamespace as Obj
from pipeline import load, guard, PolicyIndex, UNKNOWN
from streamlit.testing.v1 import AppTest


def fake():
    """Return a mock that ranks intake first for an intake question."""
    api = MagicMock()
    api.embeddings.create.side_effect = lambda input, **kw: Obj(data=[
        Obj(index=i, embedding=[2, 0] if "intake" in x.lower() else [0, 1])
        for i, x in enumerate(input)])
    api.chat.completions.create.return_value.choices = [Obj(message=Obj(content="Bring photo identification [1]."))]
    return api


class Checks(unittest.TestCase):
    def test_guard(self):
        self.assertTrue(guard("Call 555-0123"))
        self.assertTrue(guard("What dose?"))
        self.assertFalse(guard("When is orientation?"))

    def test_sources(self):
        api = fake()
        self.assertEqual(len(load()), 12)
        idx = PolicyIndex(api, load())
        answer, hits = idx.answer(api, "intake", [])
        self.assertEqual(len(hits), 3)
        self.assertEqual(hits[0][1], 1)
        api.chat.completions.create.return_value.choices[0].message.content = "Invented [7]"
        self.assertEqual(idx.answer(api, "test", [ "intake" ])[0], UNKNOWN)

    @patch.dict("os.environ", OPENAI_API_KEY="mock")
    @patch("openai.OpenAI")
    def test_ui(self, constructor):
        constructor.return_value = fake()
        ui = AppTest.from_file("app.py").run()
        self.assertFalse(ui.exception)
        ui.chat_input[0].set_value("What to bring to intake?").run()
        self.assertEqual(len(ui.chat_message), 2)
        ui.multiselect[0].select("Finance").run()
        self.assertFalse(ui.chat_message)
        self.assertEqual(ui.metric[1].value, "3")
        self.assertFalse(ui.exception)
