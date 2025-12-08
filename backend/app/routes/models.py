from typing import List

from fastapi import APIRouter

from ..schemas.model import ModelClass, ModelInfo

router = APIRouter(prefix="/api/models", tags=["models"])

# VisDrone VID 클래스(고정 순서/ID)
DEFAULT_CLASSES: List[ModelClass] = [
    ModelClass(id=0, name="pedestrian"),
    ModelClass(id=1, name="people"),
    ModelClass(id=2, name="bicycle"),
    ModelClass(id=3, name="car"),
    ModelClass(id=4, name="van"),
    ModelClass(id=5, name="truck"),
    ModelClass(id=6, name="tricycle"),
    ModelClass(id=7, name="awning-tricycle"),
    ModelClass(id=8, name="bus"),
    ModelClass(id=9, name="motor"),
]


@router.get("/classes", response_model=ModelInfo)
def list_classes() -> ModelInfo:
    """Return static model/class metadata."""
    return ModelInfo(model_name="small_obj_det_v1", classes=DEFAULT_CLASSES)
