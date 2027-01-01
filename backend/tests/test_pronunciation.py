"""Pronunciation coach. Recognizer outputs here are real ones from the int8
wav2vec2 model on Kokoro speech (native voice vs an American voice), recorded
while building the coach (docs/REAL_MODELS.md)."""

import pytest
from fastapi.testclient import TestClient

from app import main as main_module
from app.main import app
from app.pronunciation.coach import assess_japanese, assess_spanish, beats
from app.store import Store

SENTENCE = "El perro de mi hermano corre rápido por la calle."
NATIVE = "e l p e r o ð e m i e r m a n o k o r e r a p i ð o p o r l a k a dʒ e".split()
AMERICAN = "ɛ l p ɛ ɹ oː d ə m aɪ h ɚ m ɑː n oʊ k ɔ d ɹ a p iː d oː p oː l ə k æ l".split()


def by_word(a):
    return {w.text: w for w in a.words}


# --------------------------------------------------------------------------- Spanish


def test_native_speech_is_all_clear():
    a = assess_spanish(SENTENCE, SENTENCE, NATIVE)
    assert (a.clear, a.total) == (10, 10) and a.issues == []
    assert a.method == "sounds+words"


def test_english_accent_gets_the_classic_diagnoses():
    a = assess_spanish(SENTENCE, "El pero de mi armano cordrapido por la cal", AMERICAN)
    w = by_word(a)
    assert w["El"].status == "good"
    assert "es_r" in w["perro"].issues
    assert "es_reduced_vowel" in w["de"].issues  # de -> "duh"
    assert "es_glide_vowel" in w["mi"].issues  # mi -> "my"
    assert "es_silent_h" in w["hermano"].issues
    assert {"es_a_vowel", "es_ll"} <= set(w["calle"].issues)
    assert a.issues[0]["id"] == "es_r"  # most frequent first
    assert set(a.issues[0]["words"]) >= {"perro", "rápido"}
    assert a.issues[0]["tip"] and a.issues[0]["drills"]


def test_understood_but_imperfect_words_are_close_not_unclear():
    a = assess_spanish(SENTENCE, "El perro de mi hermano corre rápido por la calle", AMERICAN)
    assert by_word(a)["perro"].status == "close"
    a = assess_spanish(SENTENCE, "el pero de", AMERICAN)
    assert by_word(a)["rápido"].status == "unclear"


def test_without_a_recognizer_spanish_falls_back_to_words():
    a = assess_spanish("Hola, ¿cómo estás?", "hola como", None)
    assert a.method == "words"
    assert [w.status for w in a.words] == ["good", "good", "unclear"]


def test_regional_accents_are_not_penalized():
    # Latin American yeísmo and seseo, Caribbean aspirated j: all fine.
    a = assess_spanish("Me llamo Cecilia.", "me llamo cecilia", "m e ʝ a m o s e s i l i a".split())
    assert a.issues == []
    a = assess_spanish("La calle.", "la calle", "l a k a ʒ e".split())  # Rioplatense
    assert a.issues == []


def test_words_cut_in_the_wrong_place_were_still_understood():
    from app.pronunciation.coach import _understood
    assert _understood(["Quiero", "un", "té"], "Quiero unte.") == {0, 1, 2}
    assert _understood(["un", "té", "sin", "leche"], "Un tesín leche") == {0, 1, 2, 3}
    assert _understood(["un", "té"], "un café") == {0}


def test_short_phrases_are_not_nitpicked():
    """Real recognizer outputs for native voices saying a phrase on its own: understood,
    but with a vowel misheard or a sound added at the edge."""
    for text, heard in [("de nada", "d ɨ n a ð ʌ r"), ("mucho gusto", "m u tʃ ʃ ɑ ɡ u s t o"),
                        ("buenos días", "b e n o s d i a s"), ("hola", "o l a s")]:
        a = assess_spanish(text, text, heard.split())
        assert a.clear == a.total and a.issues == [], (text, a.words)
    # The clear English-speaker habits still show, and so does not being understood.
    assert assess_spanish("gracias", "gracias", "ɡ ɹ a s i a s".split()).issues[0]["id"] == "es_r"
    assert assess_spanish("me llamo", "me llamo", "m e l a m o".split()).issues[0]["id"] == "es_ll"
    assert assess_spanish("de nada", "donado", "d ə n ɛ d ə".split()).clear == 0
    # In a longer sentence, vowels count as before.
    long = assess_spanish("Hola, me llamo Ana y soy de aquí.", "hola me llamo ana y soy de aqui",
                          "o l ə m e ʝ a m o a n a i s o i d e a k i".split())
    assert by_word(long)["Hola"].status == "close"


def test_the_learners_own_name_is_not_judged():
    """ "Me llamo …" is finished with a name the coach can't know: its sounds must not
    count against "llamo", also when the name ends in the same vowel."""
    said = "o l a m e ʝ a m o dʒ ɑ n p a b l o".split()
    a = assess_spanish("Hola, me llamo …", "hola me llamo john pablo", said)
    assert [(w.text, w.status) for w in a.words] == [("Hola", "good"), ("me", "good"), ("llamo", "good")]
    # What is asked for is still judged, name or not.
    a = assess_spanish("Hola, me llamo …", "hola me john", "o l a m aɪ dʒ ɑ n".split())
    assert by_word(a)["llamo"].status == "unclear"
    # And without the … extra sounds count, as before.
    said = "o l a j o m e ʝ a m o dʒ ɑ n p a b l o".split()
    assert assess_spanish("Hola, yo me llamo", "hola yo me llamo john pablo", said).clear < 4
    assert assess_spanish("Hola, yo me llamo …", "hola yo me llamo john pablo", said).clear == 4


# --------------------------------------------------------------------------- Japanese


def test_beats_make_long_vowel_spellings_equal():
    assert beats("おばあさん") == ["お", "ば", "ー", "さ", "ん"]
    assert beats("がっこう") == beats("ガッコー") == ["が", "っ", "こ", "ー"]
    assert beats("せんせい") == ["せ", "ん", "せ", "ー"]


def test_japanese_native_transcript_is_all_clear():
    a = assess_japanese("ちょっと まって ください。", "ちょっと待ってください")
    assert a.clear == a.total == 3 and a.issues == []
    assert [w.text for w in a.words if w.status] == ["ちょっと", "まって", "ください"]


def test_missing_long_vowel_is_found_on_the_right_word():
    a = assess_japanese("おばあさんに あいました。", "おばさんにあいました")
    w = by_word(a)
    assert w["おばあさん"].issues == ["ja_long_vowel"] and w["あいました"].status == "good"
    # おばさん is a different word ("aunt"): not "understood".
    assert w["おばあさん"].status == "unclear"


def test_missing_small_tsu():
    a = assess_japanese("ちょっと まって ください。", "ちょと まて ください")
    w = by_word(a)
    assert w["ちょっと"].issues == ["ja_small_tsu"] and w["まって"].issues == ["ja_small_tsu"]
    assert w["ください"].status == "good"


def test_heavily_accented_japanese_is_unclear_with_specific_issues():
    # Whisper's real transcript of an American voice reading romaji.
    a = assess_japanese("ちょっと まって ください。", "チョート・メット・キューデサイ")
    w = by_word(a)
    assert w["ちょっと"].issues == ["ja_small_tsu"]  # ちょーと: the っ became length
    assert "ja_vowel" in w["まって"].issues  # ま -> め
    assert a.clear == 0


# --------------------------------------------------------------------------- store + API


def test_weak_sounds_recur_across_attempts(tmp_path):
    store = Store(str(tmp_path / "p.db"))
    store.add_pron_attempt("u", "es", "x", 3, 5, ["es_r", "es_r", "es_glide_vowel"])
    store.add_pron_attempt("u", "es", "y", 4, 4, [])
    store.add_pron_attempt("u", "es", "z", 2, 4, ["es_r"])
    s = store.pron_summary("u", "es")
    assert s["attempts"] == 3 and (s["clear_words"], s["total_words"]) == (9, 13)
    assert s["issues"][0] == {"id": "es_r", "count": 2}
    assert store.delete_user("u")["pron_attempts"] == 3


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module.settings, "providers", "mock")
    monkeypatch.setattr(main_module.settings, "db_path", str(tmp_path / "pron.db"))
    with TestClient(app) as c:
        c.get("/api/auth/me")  # a browser's first visit: starts a guest session
        yield c


def test_assess_endpoint_records_the_attempt(client):
    resp = client.post(
        "/api/pronunciation/assess",
        params={"lang": "es", "text": "El perro corre rápido."},
        content=b"RIFF....fake audio",
    )
    data = resp.json()
    assert resp.status_code == 200 and data["method"] == "sounds+words"
    # The mock recognizer swaps in an English r: those words get the r tip.
    assert data["issues"][0]["id"] == "es_r"
    assert {w["text"]: w["status"] for w in data["words"]}["El"] == "good"
    for _ in range(1):
        client.post(
            "/api/pronunciation/assess",
            params={"lang": "es", "text": "Pero el carro es caro."},
            content=b"x",
        )
    practice = client.get("/api/pronunciation/practice", params={"lang": "es"}).json()
    assert practice["summary"]["attempts"] == 2
    assert practice["weak"][0]["id"] == "es_r" and practice["weak"][0]["count"] == 2
    assert {d["id"] for d in practice["drills"]} >= {"es_r", "es_silent_h"}


def test_assess_rejects_bad_input(client):
    assert client.post("/api/pronunciation/assess", params={"text": "hola", "lang": "xx"}, content=b"x").status_code == 400
    assert client.post("/api/pronunciation/assess", params={"text": " "}, content=b"x").status_code == 400
    assert client.post("/api/pronunciation/assess", params={"text": "a" * 201}, content=b"x").status_code == 400
    assert client.post("/api/pronunciation/assess", params={"text": "hola"}, content=b"").status_code == 400


def test_practice_offers_the_learners_own_sentences(client):
    def until(ws, kind):
        while True:
            msg = ws.receive()
            if msg.get("text") and f'"type": "{kind}"' in msg["text"].replace('":"', '": "'):
                return

    with client.websocket_connect("/ws?lang=es&level=A2") as ws:
        until(ws, "ready")
        ws.send_json({"type": "user_text", "text": "yo sabo cocinar"})
        until(ws, "analysis")
    practice = client.get("/api/pronunciation/practice", params={"lang": "es"}).json()
    assert practice["from_conversation"]  # Kai's own replies, as short sentences
    assert all(len(s.split()) <= 12 for s in practice["from_conversation"])
    assert practice["from_deck"]  # example sentences from cards


def test_speak_returns_audio(client):
    resp = client.post("/api/speak", json={"text": "Hola, ¿qué tal?", "lang": "es", "slow": True})
    assert resp.status_code == 200 and resp.headers["content-type"] == "audio/wav"
    assert client.post("/api/speak", json={"text": "", "lang": "es"}).status_code == 400


def test_ruby_endpoint(client):
    segs = client.get("/api/ruby", params={"text": "今日は", "lang": "ja"}).json()["ruby"]
    assert any(s["furi"] == "きょう" for s in segs)
    assert client.get("/api/ruby", params={"text": "hola", "lang": "es"}).json()["ruby"] is None


def test_progress_includes_sounds_to_work_on(client):
    for text in ("El perro corre.", "Pero el carro es caro."):
        client.post("/api/pronunciation/assess", params={"lang": "es", "text": text}, content=b"x")
    pron = client.get("/api/progress", params={"lang": "es"}).json()["pronunciation"]
    assert pron["attempts"] == 2
    assert pron["issues"][0] == {"id": "es_r", "count": 2, "title": "The Spanish r"}


def test_held_consonants_from_the_recognizer_are_not_errors():
    # Real output for native voices: "tʃ tʃ" (held) and "ɾ r" (tap then trill).
    text = "Hola, hoy hace mucho calor en la ciudad."
    heard = "o l a o j a s e m u tʃ tʃ o k a l o ɾ r e n l a s j u ð a ð".split()
    a = assess_spanish(text, text, heard)
    assert a.issues == [] and a.clear == a.total


def test_particle_spelled_as_its_sound_is_not_an_error():
    # Whisper wrote お for を (real transcript for a native voice).
    a = assess_japanese("きってを かいました。", "切ってお買いました")
    assert a.issues == [] and a.clear == a.total
