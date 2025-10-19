# tests/test_converter.py
import io
import json
import pytest
from app import converter
import sys
import os

# Dynamically add the parent directory to the Python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

def make_filelike(obj):
    # returns a BytesIO-like object with JSON content
    s = json.dumps(obj)
    return io.BytesIO(s.encode("utf-8"))

def test_flatten_simple_dict():
    d = {"a": 1, "b": {"c": 2}}
    flat = converter.flatten_json(d)
    assert flat["a"] == 1
    assert flat["b.c"] == 2

def test_flatten_list_of_primitives():
    obj = {"arr": [1,2,3]}
    flat = converter.flatten_json(obj)
    assert flat["arr"] == [1,2,3]

def test_flatten_list_of_dicts():
    obj = {"arr": [{"x":1}, {"x":2}]}
    flat = converter.flatten_json(obj)
    # keys should include arr.0.x and arr.1.x
    assert flat["arr.0.x"] == 1
    assert flat["arr.1.x"] == 2

def test_flatten_deeply_nested():
    obj = {"a": {"b": [{"c": {"d": 5}}]}}
    flat = converter.flatten_json(obj)
    assert flat["a.b.0.c.d"] == 5

def test_json_to_csv_inmemory_with_root_list_of_dicts():
    obj = [{"x":1, "y":2}, {"x":3, "y":4}]
    fp = make_filelike(obj)
    buffer, rows = converter.json_to_csv_inmemory(fp)
    assert rows == 2
    csv_text = buffer.getvalue()
    assert "x" in csv_text and "y" in csv_text

def test_json_to_csv_inmemory_with_root_dict():
    obj = {"x":1, "y":{"z":2}}
    fp = make_filelike(obj)
    buffer, rows = converter.json_to_csv_inmemory(fp)
    assert rows == 1
    csv_text = buffer.getvalue()
    assert "x" in csv_text and "y.z" in csv_text

def test_json_to_csv_inmemory_malformed_json_raises():
    bad = b'{"x": 1, "y": }'
    fp = io.BytesIO(bad)
    with pytest.raises(Exception):
        converter.json_to_csv_inmemory(fp)
