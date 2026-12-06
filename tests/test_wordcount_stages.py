from __future__ import annotations

import unittest

from src.stages.wordcount import map_stage, reduce_stage, shuffle_sort_stage


class TestWordcountStages(unittest.TestCase):
    def test_map_shuffle_reduce_pipeline(self) -> None:
        lines = [
            "dados big data dados\n",
            "Big spark dados\r\n",
        ]
        mapped = map_stage(lines)
        self.assertEqual(
            mapped,
            [
                ("dados", 1),
                ("big", 1),
                ("data", 1),
                ("dados", 1),
                ("Big", 1),
                ("spark", 1),
                ("dados", 1),
            ],
        )

        shuffled = shuffle_sort_stage(mapped)
        self.assertEqual(
            shuffled,
            [
                ("Big", [1]),
                ("big", [1]),
                ("dados", [1, 1, 1]),
                ("data", [1]),
                ("spark", [1]),
            ],
        )

        reduced = reduce_stage(shuffled)
        self.assertEqual(
            reduced,
            [
                {"word": "dados", "count": 3},
                {"word": "Big", "count": 1},
                {"word": "big", "count": 1},
                {"word": "data", "count": 1},
                {"word": "spark", "count": 1},
            ],
        )


if __name__ == "__main__":
    unittest.main()
