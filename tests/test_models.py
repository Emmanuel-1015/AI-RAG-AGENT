from backend.app.ollama_status import has_model


def test_has_model_accepts_tags_and_quantized_names():
    names = ["qwen2.5:7b", "nomic-embed-text:latest", "llama3.1:8b-instruct-q4_0"]
    assert has_model(names, "qwen2.5:7b")
    assert has_model(names, "nomic-embed-text")
    assert has_model(names, "llama3.1:8b")
    assert not has_model(names, "missing:7b")
