"""SANGAMA core rules layer.

Pure, deterministic, network-free logic. Nothing in this package calls an LLM,
a phone line, a database or a payment service. Everything that decides what a
buyer may be offered lives here, so it can be tested exhaustively.

Money is always integer paise (1 rupee = 100 paise). No floats for money.
"""
