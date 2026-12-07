"""The webshop of a challenge: the player buys products, every purchase becomes a row in a
published table (docs/shop-entscheide.md).

- models.py: Shop (the settings: prices, balance, loyalty card), Purchase, NotEnoughBalance.
  Only data.

- rows.py: with_purchases, turns the purchases into rows of the published tables for the sandbox.
- service.py: ShopService, show the shop and buy (all or nothing, within the balance).
- captcha.py: CaptchaStore and draw, the SVG captcha that tops up the balance.
- routes.py: the endpoints GET .../shop, POST .../shop/purchases, GET .../shop/captcha,
  POST .../shop/topup.

The purchases and top-ups of a player are kept in game.db (app/storage/store.py).
"""

from .models import NotEnoughBalance, Purchase, Shop

__all__ = ["NotEnoughBalance", "Purchase", "Shop"]
