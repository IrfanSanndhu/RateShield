import asyncio

from fastapi import APIRouter, Depends, Response

from app.core.middleware import ApiKeyContext, build_rate_limit_headers, require_api_key

router = APIRouter(prefix="/protected", tags=["protected"])


@router.get("/hello")
async def protected_hello(
    response: Response,
    context: ApiKeyContext = Depends(require_api_key),
) -> dict[str, str]:
    response.headers.update(build_rate_limit_headers(context.rate_limit))
    return {"message": "Hello from RateShield"}


@router.get("/heavy")
async def protected_heavy(
    response: Response,
    context: ApiKeyContext = Depends(require_api_key),
) -> dict[str, str]:
    await asyncio.sleep(0.25)
    response.headers.update(build_rate_limit_headers(context.rate_limit))
    return {"message": "Heavy work complete"}
