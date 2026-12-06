from __future__ import annotations

import unittest

from src.stages.nosql import parse_catalog, print_catalog


class TestNosqlRoundTrip(unittest.TestCase):
    def test_roundtrip_property(self) -> None:
        raw_catalog = """
        [
          {
            "product_id": "2001",
            "category": "livros",
            "brand": "acme",
            "price": "341.58",
            "title": "premium livro acme"
          },
          {
            "product_id": 2000,
            "category": "eletronicos",
            "brand": "acme",
            "price": 373.36,
            "title": "mega tenis acme"
          }
        ]
        """
        parsed_once = parse_catalog(raw_catalog)
        printed = print_catalog(parsed_once)
        parsed_twice = parse_catalog(printed)

        self.assertEqual(parsed_twice, parsed_once)


if __name__ == "__main__":
    unittest.main()
