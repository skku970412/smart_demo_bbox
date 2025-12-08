from typing import List

from pydantic import BaseModel


class ModelClass(BaseModel):
    id: int
    name: str


class ModelInfo(BaseModel):
    model_name: str
    classes: List[ModelClass]
