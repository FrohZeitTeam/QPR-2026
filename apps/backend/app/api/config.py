from fastapi import APIRouter

router = APIRouter(prefix="/api/config", tags=["config"])


@router.get("")
def get_config():
    return {
        "pruefteil_options": ["1a", "1b"],
        "roles": ["inhaber", "qmb", "pflegekraft"],
    }
