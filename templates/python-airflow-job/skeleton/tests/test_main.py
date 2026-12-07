"""Tekton her push'ta imaj build etmeden once calistirir: python -m pytest tests"""
from main import run


def test_run_ozet_doner():
    sonuc = run()
    assert sonuc["uygulama"] == "${{ values.name }}"
