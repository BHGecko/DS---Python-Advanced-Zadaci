from pydantic import BaseModel, Field


class RecipeBase(BaseModel):
    name: str = Field(..., min_length=1, description="Naziv recepta")
    description: str | None = None
    ingredients: str | None = None
    instructions: str | None = None
    cuisine: str | None = None
    difficulty: str | None = None
    prep_time: int | None = Field(default=None, ge=1, description="Vrijeme pripreme u minutama")
    category_id: int | None = None


class RecipeCreate(RecipeBase):
    pass


class Recipe(RecipeBase):
    id: int