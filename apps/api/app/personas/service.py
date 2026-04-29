from pydantic import BaseModel


class PersonaSummary(BaseModel):
    name: str
    slug: str
    summary: str


class PersonaListResponse(BaseModel):
    items: list[PersonaSummary]


def list_personas() -> list[PersonaSummary]:
    return [
        PersonaSummary(
            name="Steve Jobs",
            slug="steve-jobs",
            summary="Product advisor",
        )
    ]
