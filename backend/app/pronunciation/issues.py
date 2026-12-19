"""Pronunciation issues: what we can detect, how to explain it, how to practise.

Intelligibility first (Derwing & Munro): each issue is something that makes a
listener work harder, not a deviation from a "native accent". Tips are short and
physical (what to do with the mouth); drills are whole sentences, because the
Japanese check is only reliable on sentences (see docs/REAL_MODELS.md).
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Issue:
    id: str
    title: str
    tip: str
    drills: tuple[str, ...]


ISSUES: dict[str, Issue] = {
    i.id: i
    for i in [
        # ------------------------------------------------------------ Spanish
        Issue(
            "es_r",
            "The Spanish r",
            "Spanish r is a quick tap of the tongue tip behind the top teeth - like the "
            "tt in American 'butter'. rr (and r at the start of a word) is the same "
            "tap, rolled. Never the English r, where the tongue curls back.",
            ("Pero el perro corre mucho.", "Mi hermano trabaja ahora.", "Quiero un carro rojo."),
        ),
        Issue(
            "es_reduced_vowel",
            "Keep every vowel full",
            "Spanish never relaxes unstressed vowels to 'uh'. Say each vowel clearly, "
            "even in small words: de = 'deh', la = 'lah', not 'duh', 'luh'.",
            ("La casa de mi madre es grande.", "Me gusta la comida de aquí.", "Es para ella."),
        ),
        Issue(
            "es_glide_vowel",
            "Pure vowels, no glide",
            "Spanish e, o and i are short and steady. Don't slide into a second sound: "
            "no = 'no', not 'noh-oo'; sé = 'seh', not 'say'; mi = 'mee', not 'my'.",
            ("No sé, pero lo veo todo.", "Yo como poco y bebo mucho.", "Mi amigo vive aquí."),
        ),
        Issue(
            "es_a_vowel",
            "The open a",
            "Spanish a is always open, like 'ah' in 'father' but short. Not the 'a' "
            "of 'cat'.",
            ("Ana canta en la casa.", "La mañana es larga.", "Tengo una gata blanca."),
        ),
        Issue(
            "es_silent_h",
            "The silent h",
            "The letter h is silent in Spanish: hola = 'ola', hermano = 'ermano'. "
            "(The breathy sound is spelled j or g: jardín, gente.)",
            ("Hola, hoy hace calor.", "Mi hermano habla mucho.", "Hay un hotel aquí."),
        ),
        Issue(
            "es_ll",
            "ll and y",
            "ll and y sound like the y in 'yes' (many speakers say a soft 'j' as in "
            "'jeans'): calle = 'ca-ye'. Never an l.",
            ("La calle es muy bonita.", "Me llamo Ana.", "Ayer llovió mucho."),
        ),
        Issue(
            "es_flap",
            "t and d stay crisp",
            "Don't turn t or d between vowels into the quick American 'tt' of "
            "'water': todo, nada, rápido. Touch the back of the top teeth.",
            ("Todo está muy rico.", "No tengo nada.", "Corre rápido."),
        ),
        Issue(
            "es_enye",
            "The ñ",
            "ñ is like 'ny' in 'canyon', one sound. It changes meaning: año (year) "
            "vs ano.",
            ("El niño tiene un año.", "Mañana voy a España.", "Me gusta la montaña."),
        ),
        Issue(
            "es_jota",
            "The j sound",
            "j (and g before e, i) is a breathy sound from the back of the mouth, "
            "like a soft 'h' or the 'ch' in Scottish 'loch' - never a hard k.",
            ("Juan juega en el jardín.", "Mi hijo trabaja lejos.", "La gente es generosa."),
        ),
        Issue(
            "es_sound",
            "A sound that didn't come through",
            "Listen to Kai's version and copy the sound slowly, then at normal speed.",
            (),
        ),
        # ----------------------------------------------------------- Japanese
        Issue(
            "ja_long_vowel",
            "Long vowels",
            "A long vowel lasts two beats and changes the word: おばあさん "
            "(grandmother) vs おばさん (aunt). Count the beats: お・ば・あ・さ・ん.",
            ("おばあさんに あいました。", "こうこうで べんきょうします。", "とおくへ いきます。"),
        ),
        Issue(
            "ja_small_tsu",
            "The small っ",
            "A small っ is a full beat of silence before the next consonant: きって "
            "= き・っ・て. Hold your mouth ready for the t, pause, then release.",
            ("きってを かいました。", "ちょっと まって ください。", "がっこうへ いきました。"),
        ),
        Issue(
            "ja_n",
            "ん is a full beat",
            "ん counts as its own beat: ほん = ほ・ん, せんせい = せ・ん・せ・い. "
            "Don't swallow it.",
            ("ほんを よみます。", "せんせいと はなしました。", "でんわを かけます。"),
        ),
        Issue(
            "ja_vowel",
            "Pure Japanese vowels",
            "Japanese has five short, steady vowels: a (ah), i (ee), u (oo, lips "
            "relaxed), e (eh), o (oh). Keep each one the same all the way through.",
            ("まいにち すしを たべます。", "ここで まって ください。", "えきの まえで あいましょう。"),
        ),
        Issue(
            "ja_sound",
            "A sound that didn't come through",
            "Listen to Kai's version and copy it beat by beat - Japanese gives every "
            "beat the same length.",
            (),
        ),
    ]
}

LANGUAGE_ISSUES = {
    "es": [i for i in ISSUES if i.startswith("es_") and ISSUES[i].drills],
    "ja": [i for i in ISSUES if i.startswith("ja_") and ISSUES[i].drills],
}
