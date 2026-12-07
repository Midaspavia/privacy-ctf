"""The endpoints of the webshop (docs/shop-entscheide.md, section 13, and frontend/API.md).
Each one only calls the ShopService, no shop rules here."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request

from ..player import game_code
from ..schemas import Captcha, CheckoutRequest, PurchaseRequest, Shop, TopupRequest
from .service import ShopService


def shop_service(request: Request) -> ShopService:
    """The one ShopService of the app (built in main.create_app)."""
    return request.app.state.shop


Code = Annotated[str, Depends(game_code)]
Shops = Annotated[ShopService, Depends(shop_service)]

router = APIRouter(prefix="/api/challenges/{challenge_id}/shop")


@router.get("")
def view(challenge_id: str, code: Code, shops: Shops) -> Shop:
    return shops.view(code, challenge_id)


@router.post("/purchases")
def buy(challenge_id: str, body: PurchaseRequest, code: Code, shops: Shops) -> Shop:
    return shops.buy(code, challenge_id, body.productId, body.quantity)


@router.post("/checkout")
def checkout(challenge_id: str, body: CheckoutRequest, code: Code, shops: Shops) -> Shop:
    return shops.checkout(code, challenge_id, [(i.productId, i.quantity) for i in body.items])


@router.get("/captcha")
def captcha(challenge_id: str, code: Code, shops: Shops) -> Captcha:
    return shops.captcha(code, challenge_id)


@router.post("/topup")
def top_up(challenge_id: str, body: TopupRequest, code: Code, shops: Shops) -> Shop:
    return shops.top_up(code, challenge_id, body.captchaId, body.solution)
