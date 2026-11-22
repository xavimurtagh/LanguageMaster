"""Task-based roleplay scenarios.

Each scenario gives the learner a concrete mission (goals) inside a realistic scene.
Kai plays the other role and must leave the communicative work to the learner;
goal completion is judged on getting the message across, not on accuracy.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Scenario:
    id: str
    title: str
    emoji: str
    min_level: str
    kai_role: str
    learner_role: str
    goals: tuple[str, ...]
    settings: dict[str, str] = field(default_factory=dict)  # lang -> scene (learner-facing)
    kai_notes: dict[str, str] = field(default_factory=dict)  # lang -> register notes (model-only)

    def setting_for(self, lang_code: str) -> str:
        return self.settings.get(lang_code) or next(iter(self.settings.values()))

    def notes_for(self, lang_code: str) -> str:
        return self.kai_notes.get(lang_code, "")

    def to_api(self, lang_code: str) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "emoji": self.emoji,
            "min_level": self.min_level,
            "setting": self.setting_for(lang_code),
            "learner_role": self.learner_role,
            "goals": list(self.goals),
        }


_SCENARIO_LIST = [
    Scenario(
        id="introductions",
        title="Meet a new friend",
        emoji="👋",
        min_level="A1",
        kai_role="a friendly participant at a language exchange meetup",
        learner_role="a newcomer at the meetup",
        goals=(
            "Say your name",
            "Say where you are from",
            "Ask your new friend a question about themselves",
        ),
        settings={
            "es": "A language exchange evening in a bar in Madrid.",
            "ja": "A language exchange meetup at a community center in Osaka.",
        },
        kai_notes={"ja": "Use simple polite です/ます form."},
    ),
    Scenario(
        id="cafe",
        title="Order at a café",
        emoji="☕",
        min_level="A1",
        kai_role="the server at a busy café",
        learner_role="a customer",
        goals=(
            "Order a drink",
            "Order something to eat",
            "Ask how much it costs",
        ),
        settings={
            "es": "A small café in Mexico City at breakfast time.",
            "ja": "A small café in Shibuya, Tokyo.",
        },
        kai_notes={
            "ja": "You may use the set phrase いらっしゃいませ, but otherwise keep to "
            "simple polite です/ます for low levels."
        },
    ),
    Scenario(
        id="directions",
        title="Ask for directions",
        emoji="🗺️",
        min_level="A2",
        kai_role="a helpful local on the street",
        learner_role="a lost tourist",
        goals=(
            "Ask how to get to the train station",
            "Check you understood by repeating the directions back",
            "Thank them and say goodbye",
        ),
        settings={
            "es": "A sunny street corner in Seville's old town.",
            "ja": "A street near Kyoto's Gion district.",
        },
        kai_notes={"ja": "Give directions with landmarks (コンビニ, 信号, 角)."},
    ),
    Scenario(
        id="hotel",
        title="Hotel check-in",
        emoji="🏨",
        min_level="A2",
        kai_role="the receptionist at a mid-range hotel",
        learner_role="a guest arriving with a reservation",
        goals=(
            "Check in under your name",
            "Ask what time breakfast is",
            "Report a problem with your room",
        ),
        settings={
            "es": "The reception desk of a hotel in Barcelona.",
            "ja": "The front desk of a business hotel in Tokyo.",
        },
        kai_notes={
            "ja": "The receptionist speaks politely; above B1 you may use light keigo "
            "(ございます, いたします)."
        },
    ),
    Scenario(
        id="doctor",
        title="At the doctor's",
        emoji="🩺",
        min_level="B1",
        kai_role="a calm, kind doctor at a walk-in clinic",
        learner_role="a patient who is not feeling well",
        goals=(
            "Describe your symptoms",
            "Say how long you have had them",
            "Ask what you should do to get better",
        ),
        settings={
            "es": "A walk-in clinic in Buenos Aires.",
            "ja": "A neighborhood clinic (クリニック) in Yokohama.",
        },
    ),
    Scenario(
        id="interview",
        title="Job interview",
        emoji="💼",
        min_level="B2",
        kai_role="a friendly but probing hiring manager",
        learner_role="a candidate for a job they choose",
        goals=(
            "Introduce your experience",
            "Describe one of your strengths with an example",
            "Ask the interviewer a question about the job",
        ),
        settings={
            "es": "A video interview with a company in Bogotá.",
            "ja": "An interview at a company in Tokyo.",
        },
        kai_notes={
            "ja": "Use polite business Japanese; expect the candidate to use です/ます "
            "and some 謙譲語, and gently model it if they don't."
        },
    ),
]

SCENARIOS: dict[str, Scenario] = {s.id: s for s in _SCENARIO_LIST}
