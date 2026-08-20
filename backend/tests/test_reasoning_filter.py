from app.providers.llm_openai_compat import ReasoningFilter, strip_reasoning


def run(chunks: list[str]) -> str:
    f = ReasoningFilter()
    out = "".join(f.feed(c) for c in chunks)
    return out + f.flush()


def test_passthrough_without_think():
    assert run(["Hola, ", "¿cómo estás?"]) == "Hola, ¿cómo estás?"


def test_removes_think_block_in_single_chunk():
    assert run(["<think>secret plan</think>¡Hola!"]) == "¡Hola!"


def test_removes_think_block_split_across_chunks():
    assert run(["<thi", "nk>razonami", "ento</th", "ink>Buenas", " tardes"]) == "Buenas tardes"


def test_unclosed_think_swallows_rest():
    assert run(["Hola<think>never closed"]) == "Hola"


def test_strip_reasoning_non_streaming():
    assert strip_reasoning("<think>x</think>  Bien.  ") == "Bien."
