from pydantic import BaseModel, Field, ConfigDict

class EmailDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    subject: str = Field(min_length=3, max_length=160)
    body: str = Field(min_length=20)
    personalisation_points: list[str] = Field(min_length=1)
