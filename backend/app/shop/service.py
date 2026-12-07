"""ShopService: what the webshop of a challenge can do (docs/shop-entscheide.md, section 13).

    view(code, challenge_id)                        products, prices, balance, own purchases
    buy(code, challenge_id, product_id, quantity)   all or nothing, within the balance
    checkout(code, challenge_id, [(id, quantity)])  the whole cart at once, all or nothing
    captcha(code, challenge_id)                     a new captcha to top up (section 14)
    top_up(code, challenge_id, captcha_id, text)    Shop.topup Rappen more if the captcha is solved

The routes (app/shop/routes.py) only call these. Locked and unknown challenges are handled by
GameService.open_challenge (403, 404), like for every other endpoint.
"""

from __future__ import annotations

from .. import schemas
from ..content.reader import ChallengeInfo
from ..errors import ApiError
from ..game import GameService
from ..storage import Store
from .captcha import CaptchaStore
from .models import NotEnoughBalance, Purchase, Shop


class ShopService:
    def __init__(self, game: GameService, store: Store, captchas: CaptchaStore | None = None):
        self.game = game
        self.store = store
        self.captchas = captchas or CaptchaStore()

    def view(self, code: str, challenge_id: str) -> schemas.Shop:
        info, shop = self._shop(code, challenge_id)
        return self._view(code, info, shop)

    def buy(self, code: str, challenge_id: str, product_id: str, quantity: int) -> schemas.Shop:
        return self.checkout(code, challenge_id, [(product_id, quantity)])

    def checkout(self, code: str, challenge_id: str, cart: list[tuple[str, int]]) -> schemas.Shop:
        info, shop = self._shop(code, challenge_id)
        catalogue = self._catalogue(info, shop)
        for product_id, _ in cart:
            if product_id not in shop.prices or product_id not in catalogue:
                raise ApiError(400, f"Unknown product: {product_id}")
        items = [(pid, shop.prices[pid]) for pid, quantity in cart for _ in range(quantity)]
        try:
            self.store.buy(
                code,
                challenge_id,
                items,
                first_sale_id=shop.first_sale_id,
                start_balance=shop.start_balance,
            )
        except NotEnoughBalance as e:
            raise ApiError(
                400,
                f"Not enough balance: this costs {chf(e.cost)}, you have {chf(e.balance)}. "
                "Solve a captcha to top up.",
            ) from None
        return self._view(code, info, shop)

    def captcha(self, code: str, challenge_id: str) -> schemas.Captcha:
        """A new captcha. It replaces an open one of the same player and challenge."""
        self._shop(code, challenge_id)  # 404 without a shop, 403 while locked
        captcha_id, svg = self.captchas.new(code, challenge_id)
        return schemas.Captcha(captchaId=captcha_id, svg=svg)

    def top_up(self, code: str, challenge_id: str, captcha_id: str, solution: str) -> schemas.Shop:
        info, shop = self._shop(code, challenge_id)
        if not self.captchas.check(code, challenge_id, captcha_id, solution):
            raise ApiError(400, "Wrong or expired captcha. Try a new one.")
        self.store.top_up(code, challenge_id, shop.topup)
        return self._view(code, info, shop)

    # -- helpers --

    def _shop(self, code: str, challenge_id: str) -> tuple[ChallengeInfo, Shop]:
        info, content = self.game.open_challenge(code, challenge_id)
        if content.shop is None:
            raise ApiError(404, "This challenge has no shop")
        return info, content.shop

    def _catalogue(self, info: ChallengeInfo, shop: Shop) -> dict[str, tuple[str, str]]:
        """product_id -> (name, category), from the published products table of the challenge."""
        table = self.game.content.tables_for(info)[shop.products_table]
        names = [c["name"] for c in table["columns"]]
        pid, name, category = (names.index(n) for n in ("product_id", "product", "category"))
        return {row[pid]: (row[name], row[category]) for row in table["rows"]}

    def _view(self, code: str, info: ChallengeInfo, shop: Shop) -> schemas.Shop:
        catalogue = self._catalogue(info, shop)
        return schemas.Shop(
            name=shop.name,
            card=shop.card,
            week=shop.week,
            balance=self.store.balance(code, info.id, shop.start_balance),
            topup=shop.topup,
            products=[
                schemas.ShopProduct(productId=pid, product=name, category=category, price=shop.prices[pid])
                for pid, (name, category) in catalogue.items()
                if pid in shop.prices
            ],
            purchases=[
                _purchase(p, catalogue) for p in self.store.purchases(code, info.id) if p.product_id in catalogue
            ],
        )


def _purchase(p: Purchase, catalogue: dict[str, tuple[str, str]]) -> schemas.ShopPurchase:
    return schemas.ShopPurchase(
        saleId=p.sale_id,
        productId=p.product_id,
        product=catalogue[p.product_id][0],
        price=p.price,
        boughtAt=p.bought_at.isoformat(),
    )


def chf(rappen: int) -> str:
    """1250 -> 'CHF 12.50'"""
    return f"CHF {rappen // 100}.{rappen % 100:02d}"
