"""Tekton her push'ta build edilen imajin icinde calistirir: python -m pytest tests"""
import pytest

from main import extract, spark_session, transform


@pytest.fixture(scope="module")
def spark():
    s = spark_session()
    yield s
    s.stop()


def test_transform_bolge_toplamlari(spark):
    sonuc = {r["bolge"]: (r["toplam"], r["adet"]) for r in transform(extract(spark)).collect()}
    assert sonuc["Marmara"] == (230.4, 3)
    assert set(sonuc) == {"Marmara", "Ege", "Akdeniz"}
