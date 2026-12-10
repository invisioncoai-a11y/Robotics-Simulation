from fastapi import APIRouter
from app.algorithms.registry import get_available_algorithms

router = APIRouter(tags=["Algorithms"])


@router.get("/algorithms")
def list_algorithms():
    return {
        "count": len(get_available_algorithms()),
        "algorithms": get_available_algorithms(),
    }

