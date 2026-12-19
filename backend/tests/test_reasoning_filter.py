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


# --- Qwen3 soft switch: thinking costs tens of seconds per turn on CPU ---

from app.config import Settings  # noqa: E402
from app.providers.llm_openai_compat import (  # noqa: E402
    NO_THINK,
    OpenAICompatLLM,
    uses_soft_think_switch,
    with_thinking_disabled,
)


def test_no_think_appended_to_system_prompt_without_mutating_input():
    messages = [{"role": "system", "content": "You are Kai."}, {"role": "user", "content": "Hola"}]
    out = with_thinking_disabled(messages)
    assert out[0]["content"].endswith(NO_THINK)
    assert out[1] == {"role": "user", "content": "Hola"}
    assert messages[0]["content"] == "You are Kai."


def test_no_think_inserts_system_message_when_missing():
    out = with_thinking_disabled([{"role": "user", "content": "Hola"}])
    assert out[0] == {"role": "system", "content": NO_THINK}
    assert len(out) == 2


def test_soft_switch_only_for_qwen3():
    assert uses_soft_think_switch("qwen3:8b")
    assert uses_soft_think_switch("Qwen/Qwen3-8B-AWQ")
    assert not uses_soft_think_switch("llama-3.3-70b-versatile")
    assert not uses_soft_think_switch("qwen2.5:7b")


def test_client_applies_switch_unless_thinking_enabled():
    msgs = [{"role": "system", "content": "S"}]
    on = OpenAICompatLLM(Settings(llm_model="qwen3:8b"))
    assert on._prepare(msgs)[0]["content"].endswith(NO_THINK)
    thinking = OpenAICompatLLM(Settings(llm_model="qwen3:8b", llm_thinking=True))
    assert thinking._prepare(msgs) == msgs
    other = OpenAICompatLLM(Settings(llm_model="llama-3.3-70b-versatile"))
    assert other._prepare(msgs) == msgs
