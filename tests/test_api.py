from __future__ import annotations
import concurrent.futures
import json
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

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


class TestApiHTTP(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]
        cls.temp_dir = tempfile.TemporaryDirectory(prefix="teste_api_")
        cls.input_dir = Path(cls.temp_dir.name)

        (cls.input_dir / "revenue_by_category.csv").write_text(
            "category,revenue\n"
            "eletronicos,679.58\n"
            "livros,885.52\n"
            "moda,251.16\n",
            encoding="utf-8",
        )

        (cls.input_dir / "dashboard_dataset.csv").write_text(
            "category,revenue,rank,pct_share\n"
            "livros,885.52,1,48.76\n"
            "eletronicos,679.58,2,37.42\n"
            "moda,251.16,3,13.83\n",
            encoding="utf-8",
        )

        (cls.input_dir / "top_categories.csv").write_text(
            "category,revenue,rank\n"
            "livros,885.52,1\n"
            "eletronicos,679.58,2\n"
            "moda,251.16,3\n",
            encoding="utf-8",
        )

        resumo = {
            "categorias_ranqueadas": ["livros", "eletronicos", "moda"],
            "event_counts": {
                "add_to_cart": 14, "purchase": 6, "view": 40
            },
            "ml_accuracy": 0.9444,
            "products_por_categoria": {
                "eletronicos": 4, "livros": 3, "moda": 3
            },
            "sentiment_counts": {"neg": 10, "neu": 3, "pos": 2},
            "top_category": "livros",
            "usuarios_com_receita": 6,
        }

        (cls.input_dir / "pipeline_summary.json").write_text(
            json.dumps(resumo, ensure_ascii=False),
            encoding="utf-8",
        )

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            cls.port = sock.getsockname()[1]

        cls.process = subprocess.Popen(
            [
                sys.executable, "-m", "src.cli",
                "--stage", "api",
                "--input", str(cls.input_dir),
                "--port", str(cls.port),
            ],
            cwd=str(cls.root),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        cls.url = f"http://127.0.0.1:{cls.port}/health"
        limite = time.monotonic() + 30

        while time.monotonic() < limite:
            if cls.process.poll() is not None:
                cls.temp_dir.cleanup()
                raise RuntimeError("A API terminou antes de iniciar.")

            try:
                with urllib.request.urlopen(cls.url, timeout=1) as resposta:
                    cls.health_status = resposta.status
                    cls.health_body = json.loads(
                        resposta.read().decode("utf-8")
                    )
                    break
            except OSError:
                time.sleep(0.2)
        else:
            cls.process.terminate()
            cls.process.wait(timeout=5)
            cls.temp_dir.cleanup()
            raise RuntimeError("A API não iniciou em até 30 segundos.")

    @classmethod
    def tearDownClass(cls):
        if cls.process.poll() is None:
            cls.process.terminate()
            cls.process.wait(timeout=5)
        cls.temp_dir.cleanup()

    def test_health_returns_ok(self):
        self.assertEqual(self.health_status, 200)
        self.assertEqual(self.health_body, {"status": "ok"})

    def test_receita_por_categoria(self):
        url = f"http://127.0.0.1:{self.port}/receita-por-categoria"
        with urllib.request.urlopen(url, timeout=5) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))

        esperado = [
            {"category": "eletronicos", "revenue": "679.58"},
            {"category": "livros", "revenue": "885.52"},
            {"category": "moda", "revenue": "251.16"},
        ]
        self.assertEqual(dados, esperado)

    def test_top_categorias(self):
        url = f"http://127.0.0.1:{self.port}/top-categorias"
        with urllib.request.urlopen(url, timeout=5) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))

        self.assertEqual(len(dados), 3)
        self.assertEqual(
            [item["category"] for item in dados],
            ["livros", "eletronicos", "moda"],
        )
        self.assertEqual([item["rank"] for item in dados], [1, 2, 3])
        self.assertEqual(dados[0]["revenue"], "885.52")
        self.assertEqual(dados[0]["pct_share"], "48.76")

    def test_resumo(self):
        url = f"http://127.0.0.1:{self.port}/resumo"
        with urllib.request.urlopen(url, timeout=5) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))

        self.assertEqual(dados["top_category"], "livros")
        self.assertEqual(dados["ml_accuracy"], 0.9444)
        self.assertEqual(dados["usuarios_com_receita"], 6)
        self.assertEqual(dados["event_counts"]["view"], 40)
        self.assertEqual(dados["sentiment_counts"]["neg"], 10)

    def test_categoria_inexistente_retorna_404(self):
        url = f"http://127.0.0.1:{self.port}/receita-por-categoria/inexistente"
        with self.assertRaises(urllib.error.HTTPError) as contexto:
            urllib.request.urlopen(url, timeout=5)
        self.assertEqual(contexto.exception.code, 404)

    def test_rota_inexistente_retorna_404(self):
        url = f"http://127.0.0.1:{self.port}/caminho-inexistente"
        with self.assertRaises(urllib.error.HTTPError) as contexto:
            urllib.request.urlopen(url, timeout=5)
        self.assertEqual(contexto.exception.code, 404)

    def test_post_retorna_405(self):
        url = f"http://127.0.0.1:{self.port}/health"
        requisicao = urllib.request.Request(url, method="POST")
        with self.assertRaises(urllib.error.HTTPError) as contexto:
            urllib.request.urlopen(requisicao, timeout=5)
        self.assertEqual(contexto.exception.code, 405)

    def test_requisicoes_concorrentes(self):
        url = f"http://127.0.0.1:{self.port}/health"

        def consultar(_):
            with urllib.request.urlopen(url, timeout=10) as resposta:
                return resposta.status

        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            resultados = list(executor.map(consultar, range(20)))

        self.assertEqual(len(resultados), 20)
        self.assertTrue(all(status == 200 for status in resultados))


if __name__ == "__main__":
    unittest.main()
