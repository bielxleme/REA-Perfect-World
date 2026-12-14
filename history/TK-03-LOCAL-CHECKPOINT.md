# Checkpoint local — TK-03 inicial

**Estado:** `PARTIAL / SYNTHETIC_VALIDATED / SOURCE_RELEASE_BLOCKED`.

Retome com Python 3.13.17 e `python -m unittest discover -s toolkit/tests -v`. O conversor está em `toolkit/conversion/data_converter.py`; testes sintéticos em `toolkit/tests/test_tk03.py`.

P0 não liberou IRs privadas: a sessão demonstrou junction/travessia, allow-list, hash e trava agregada, mas não conseguiu criar uma fixture de symlink sem alterar privilégios. Não abra as IRs de experiência/classes até que essa proteção seja demonstrada ou haja decisão humana explícita sobre o risco residual.
