"""Testes unitários para utilitários e validações do RecrutadorAI."""

import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

BACKEND_DIR = Path(__file__).resolve().parent.parent / "recrutadorai_webapp_final" / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Stub leve para evitar carregar PyTorch/SentenceTransformer apenas ao validar rotas/helpers
if "sentence_transformers" not in sys.modules:
    st_stub = types.ModuleType("sentence_transformers")
    st_stub.SentenceTransformer = object
    st_stub.util = types.SimpleNamespace(pytorch_cos_sim=lambda a, b: [[0.0]])
    sys.modules["sentence_transformers"] = st_stub

import ai_utils  # noqa: E402
import main  # noqa: E402


class TestRecrutadorAI(unittest.TestCase):
    def test_clean_text_normalizes_punctuation_and_case(self):
        self.assertEqual(ai_utils.clean_text("  Python, FastAPI & SQL! "), "python fastapi sql")

    def test_analyze_candidates_handles_empty_list(self):
        self.assertEqual(ai_utils.analyze_candidates("Dev Python", []), [])

    def test_analyze_candidates_ranks_using_tfidf_and_mocked_semantic(self):
        with patch.object(ai_utils, "semantic_similarity", return_value=ai_utils.np.array([0.9, 0.2])):
            ranked = ai_utils.analyze_candidates(
                "Desenvolvedor Python FastAPI",
                [
                    {"filename": "ana.pdf", "text": "Experiência com Python e FastAPI"},
                    {"filename": "bia.docx", "text": "Design gráfico e ilustração"},
                ],
            )
        self.assertEqual([r["filename"] for r in ranked], ["ana.pdf", "bia.docx"])
        self.assertGreater(ranked[0]["score"], ranked[1]["score"])

    def test_safe_filename_blocks_path_traversal_and_invalid_ext(self):
        self.assertEqual(main._safe_filename("../../curriculo.pdf"), "curriculo.pdf")
        with self.assertRaises(main.HTTPException):
            main._safe_filename("malware.exe")
        with self.assertRaises(main.HTTPException):
            main._safe_filename("")


if __name__ == "__main__":
    unittest.main()
