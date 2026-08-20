from pydantic import BaseModel, Field


class Correction(BaseModel):
    original: str
    corrected: str
    explanation: str = ""
    error_type: str = "other"


class VocabItem(BaseModel):
    term: str
    reading: str | None = None  # kana for Japanese, null elsewhere
    meaning_en: str = ""
    example: str = ""


class TurnAnalysis(BaseModel):
    corrections: list[Correction] = Field(default_factory=list)
    new_vocab: list[VocabItem] = Field(default_factory=list)
    level_estimate: str | None = None


class ReviewCardOut(BaseModel):
    id: int
    term: str
    reading: str | None
    meaning_en: str
    example: str
    due: str


class GradeIn(BaseModel):
    card_id: int
    rating: int = Field(ge=1, le=4)  # 1=Again 2=Hard 3=Good 4=Easy
