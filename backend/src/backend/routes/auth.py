from fastapi import APIRouter

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
async def login():
    return {"Message": "Hello to login"}


@router.post("/register")
async def register():
    return {"Message": "Hello to register"}
