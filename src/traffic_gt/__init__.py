"""Recolección y análisis del retraso por congestión en la Ciudad de Guatemala."""


def main() -> None:
    from .collector import main as collector_main

    collector_main()
