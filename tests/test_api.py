from __future__ import annotations

import importlib
import importlib.util
import unittest

HAS_SKLEARN = importlib.util.find_spec("sklearn") is not None
HAS_PYSPARK = importlib.util.find_spec("pyspark") is not None


class TestApiStage(unittest.TestCase):
    @unittest.skipIf(
        not (HAS_SKLEARN and HAS_PYSPARK),
        "dependencias de runtime (sklearn/pyspark) ausentes neste interpretador Python",
    )
    def test_api_module_imports_and_exposes_interface(self) -> None:
        api_mod = importlib.import_module("src.stages.api")
        public_callables = [
            name
            for name, obj in vars(api_mod).items()
            if not name.startswith("_") and callable(obj)
        ]
        has_app = any(hasattr(api_mod, attr) for attr in ("app", "application", "create_app"))
        self.assertTrue(
            bool(public_callables) or has_app,
            "src/stages/api.py deve expor ao menos uma funcao publica ou aplicacao.",
        )


if __name__ == "__main__":
    unittest.main()
