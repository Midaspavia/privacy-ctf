import {
  Component,
  computed,
  effect,
  inject,
  input,
  output,
  signal,
  untracked,
} from '@angular/core';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';
import { ApiService } from '../api.service';
import { errorText } from '../errors';
import { Shop } from '../models';

/** a quantity field: a whole number from 1 to 10, the limit per product of the backend */
function clampQuantity(value: number): number {
  return Math.min(10, Math.max(1, Math.round(Number(value) || 1)));
}

/** 1250 -> "CHF 12.50" (the backend counts in Rappen) */
export function chf(rappen: number): string {
  return `CHF ${Math.floor(rappen / 100)}.${String(rappen % 100).padStart(2, '0')}`;
}

/**
 * The webshop of a challenge (docs/shop-entscheide.md). Shown by the challenge page when
 * `hasShop` is true. Every bought item becomes a row in the challenge's tables, so after
 * buying the player runs the query again.
 */
@Component({
  selector: 'app-shop',
  imports: [FormsModule],
  styles: `
    .shop {
      border: 1px solid #9bb7a0;
      background: #f6fbf7;
      padding: 0.4rem 1rem 0.8rem;
    }
    .card {
      display: flex;
      gap: 1.5rem;
      flex-wrap: wrap;
      align-items: baseline;
    }
    .balance {
      font-size: 1.15rem;
      font-weight: bold;
    }
    .qty {
      width: 3.5rem;
    }
    .price {
      text-align: right;
      white-space: nowrap;
    }
    .categories {
      display: flex;
      flex-wrap: wrap;
      gap: 0.4rem;
    }
    .categories button[aria-pressed='true'] {
      background: #2e7d4f;
      border-color: #2e7d4f;
      color: #fff;
    }
    .cart {
      border: 1px solid #9bb7a0;
      background: #fff;
      padding: 0.2rem 1rem 0.8rem;
      margin-top: 1rem;
    }
    .total {
      font-weight: bold;
    }
    .captcha img {
      display: block;
      border: 1px solid #bbb;
      margin: 0.4rem 0;
    }
  `,
  template: `
    <section class="shop">
      @if (loadError()) {
        <p class="error">{{ loadError() }}</p>
      }
      @if (shop(); as s) {
        <h2>🛒 {{ s.name }}</h2>
        <div class="card">
          <span
            >Customer number: <code>{{ s.card }}</code></span
          >
          <span class="balance">Balance: {{ chf(s.balance) }}</span>
          <button (click)="newCaptcha()">Top up {{ chf(s.topup) }}</button>
        </div>
        <p class="muted">
          Every item you buy is a new row in the table of sales (your card, week {{ s.week }}). Run
          your query again after buying.
        </p>

        @if (message()) {
          <p [class]="messageOk() ? 'ok' : 'error'">{{ message() }}</p>
        }

        @if (captchaUrl(); as url) {
          <div class="captcha box">
            <p><strong>Top up:</strong> type the characters you see.</p>
            <img [src]="url" alt="captcha" width="260" height="90" />
            <input
              name="captcha"
              [(ngModel)]="captchaText"
              autocomplete="off"
              placeholder="6 characters"
              (keydown.enter)="topUp()"
            />
            <button (click)="topUp()" [disabled]="busy()">Check</button>
            <button (click)="newCaptcha()">New captcha</button>
          </div>
        }

        <h3>Products</h3>
        <!-- Categories first, so the player is not faced with the whole catalogue at once. -->
        <p class="categories">
          @for (cat of categories(); track cat.name) {
            <button
              type="button"
              [attr.aria-pressed]="category() === cat.name"
              (click)="category.set(category() === cat.name ? null : cat.name)"
            >
              {{ cat.name }} ({{ cat.count }})
            </button>
          }
        </p>
        <p>
          <input name="filter" [(ngModel)]="filter" placeholder="…or search all products" />
        </p>
        @if (products().length === 0) {
          <p class="muted">
            {{ filter().trim() ? 'No product matches.' : 'Choose a category to see its products.' }}
          </p>
        } @else {
          <table>
            <thead>
              <tr>
                <th>product</th>
                <th>category</th>
                <th>price</th>
                <th>bought by you</th>
                <th>quantity</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              @for (p of products(); track p.productId) {
                <tr>
                  <td>{{ p.product }}</td>
                  <td>{{ p.category }}</td>
                  <td class="price">{{ chf(p.price) }}</td>
                  <td>{{ boughtByYou()[p.productId] || 0 }}×</td>
                  <td>
                    <input
                      class="qty"
                      type="number"
                      min="1"
                      max="10"
                      [name]="'qty-' + p.productId"
                      [ngModel]="quantity(p.productId)"
                      (ngModelChange)="setQuantity(p.productId, $event)"
                    />
                  </td>
                  <td>
                    <button type="button" (click)="addToCart(p.productId)">Add to cart</button>
                  </td>
                </tr>
              }
            </tbody>
          </table>
        }

        <div class="cart">
          <h3>Your cart</h3>
          @if (cartLines().length === 0) {
            <p class="muted">Your cart is empty.</p>
          } @else {
            <table>
              <thead>
                <tr>
                  <th>product</th>
                  <th>quantity</th>
                  <th>price</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                @for (line of cartLines(); track line.productId) {
                  <tr>
                    <td>{{ line.product }}</td>
                    <td>
                      <input
                        class="qty"
                        type="number"
                        min="1"
                        max="10"
                        [name]="'cart-' + line.productId"
                        [ngModel]="line.quantity"
                        (ngModelChange)="setCartQuantity(line.productId, $event)"
                      />
                    </td>
                    <td class="price">{{ chf(line.price * line.quantity) }}</td>
                    <td>
                      <button type="button" (click)="removeFromCart(line.productId)">Remove</button>
                    </td>
                  </tr>
                }
              </tbody>
              <tfoot>
                <tr class="total">
                  <td colspan="2">Total</td>
                  <td class="price">{{ chf(cartTotal()) }}</td>
                  <td></td>
                </tr>
              </tfoot>
            </table>
            @if (cartTotal() > s.balance) {
              <p class="error">
                Not enough balance: the cart costs {{ chf(cartTotal()) }}, you have
                {{ chf(s.balance) }}. Remove items or top up.
              </p>
            } @else {
              <p class="muted">Balance after buying: {{ chf(s.balance - cartTotal()) }}</p>
            }
            <button
              type="button"
              (click)="checkout()"
              [disabled]="busy() || cartTotal() > s.balance"
            >
              Buy for {{ chf(cartTotal()) }}
            </button>
          }
        </div>

        <h3>Your purchases</h3>
        @if (s.purchases.length === 0) {
          <p class="muted">Nothing bought yet.</p>
        } @else {
          <div class="scroll">
            <table>
              <thead>
                <tr>
                  <th>sale_id</th>
                  <th>product</th>
                  <th>price</th>
                  <th>time</th>
                </tr>
              </thead>
              <tbody>
                @for (p of s.purchases; track p.saleId) {
                  <tr>
                    <td>{{ p.saleId }}</td>
                    <td>{{ p.product }}</td>
                    <td class="price">{{ chf(p.price) }}</td>
                    <td>{{ time(p.boughtAt) }}</td>
                  </tr>
                }
              </tbody>
            </table>
          </div>
        }
      }
    </section>
  `,
})
export class ShopComponent {
  private readonly api = inject(ApiService);

  readonly challengeId = input.required<string>();
  /** emitted after a purchase, so the page can tell the player to run the query again */
  readonly bought = output<void>();

  readonly shop = signal<Shop | null>(null);
  readonly loadError = signal('');
  readonly message = signal('');
  readonly messageOk = signal(false);
  readonly busy = signal(false);

  readonly filter = signal('');
  readonly category = signal<string | null>(null);
  private readonly quantities = signal<Record<string, number>>({});
  /** productId -> quantity, kept until the player buys or leaves the page */
  private readonly cart = signal<Record<string, number>>({});

  private readonly captchaId = signal('');
  readonly captchaUrl = signal<string | null>(null);
  readonly captchaText = signal('');

  readonly chf = chf;

  /** the categories in catalogue order, with the number of products in each */
  readonly categories = computed(() => {
    const counts = new Map<string, number>();
    for (const p of this.shop()?.products ?? []) {
      counts.set(p.category, (counts.get(p.category) ?? 0) + 1);
    }
    return [...counts].map(([name, count]) => ({ name, count }));
  });

  /** a search looks through all products, otherwise the chosen category is shown */
  readonly products = computed(() => {
    const words = this.filter().trim().toLowerCase();
    const all = this.shop()?.products ?? [];
    if (words) {
      return all.filter((p) => `${p.product} ${p.category}`.toLowerCase().includes(words));
    }
    return all.filter((p) => p.category === this.category());
  });

  /** productId -> how often this player bought it (only their own purchases, never all sales) */
  readonly boughtByYou = computed(() => {
    const counts: Record<string, number> = {};
    for (const p of this.shop()?.purchases ?? [])
      counts[p.productId] = (counts[p.productId] ?? 0) + 1;
    return counts;
  });

  readonly cartLines = computed(() =>
    (this.shop()?.products ?? [])
      .filter((p) => this.cart()[p.productId])
      .map((p) => ({ ...p, quantity: this.cart()[p.productId] })),
  );

  readonly cartTotal = computed(() =>
    this.cartLines().reduce((sum, line) => sum + line.price * line.quantity, 0),
  );

  constructor() {
    effect(() => {
      const id = this.challengeId();
      untracked(() => void this.load(id));
    });
  }

  quantity(productId: string): number {
    return this.quantities()[productId] ?? 1;
  }

  setQuantity(productId: string, value: number) {
    this.quantities.update((q) => ({ ...q, [productId]: clampQuantity(value) }));
  }

  /** Adding a product again raises its quantity, up to 10 (the limit of the backend). */
  addToCart(productId: string) {
    const quantity = (this.cart()[productId] ?? 0) + this.quantity(productId);
    this.setCartQuantity(productId, quantity);
    const name = this.shop()?.products.find((p) => p.productId === productId)?.product;
    this.show(`${name} is in your cart (${this.cart()[productId]}×).`, true);
  }

  setCartQuantity(productId: string, value: number) {
    this.cart.update((c) => ({ ...c, [productId]: clampQuantity(value) }));
  }

  removeFromCart(productId: string) {
    this.cart.update(({ [productId]: _, ...rest }) => rest);
  }

  /** "16.11.2026, 14:03:12" in the player's own time zone */
  time(iso: string): string {
    return new Date(iso).toLocaleString();
  }

  /** Buys the whole cart in one call: all or nothing. */
  async checkout() {
    const items = this.cartLines().map((l) => ({ productId: l.productId, quantity: l.quantity }));
    if (items.length === 0) return;
    const count = items.reduce((sum, i) => sum + i.quantity, 0);
    const ok = await this.call(
      () => this.api.checkout(this.challengeId(), items),
      `Bought ${count} item(s). Run your query again to see the new sales.`,
    );
    if (ok) {
      this.cart.set({});
      this.bought.emit();
    }
  }

  async newCaptcha() {
    this.captchaText.set('');
    try {
      const c = await firstValueFrom(this.api.captcha(this.challengeId()));
      this.captchaId.set(c.captchaId);
      // shown as an image: an <img> never runs anything inside the SVG. Angular allows data:
      // addresses in [src] (it only blocks javascript:), so no bypassSecurityTrustUrl is needed
      this.captchaUrl.set('data:image/svg+xml;charset=utf-8,' + encodeURIComponent(c.svg));
    } catch (e) {
      this.show(errorText(e), false);
    }
  }

  async topUp() {
    const s = this.shop();
    // busy: a second click while the first check runs would use the solved captcha up
    if (!s || this.busy() || !this.captchaText().trim()) return;
    const ok = await this.call(
      () => this.api.topUp(this.challengeId(), this.captchaId(), this.captchaText()),
      `Topped up ${chf(s.topup)}.`,
    );
    // every try uses the captcha up: close it after success, show a new one after a mistake
    if (ok) {
      this.captchaUrl.set(null);
    } else {
      const error = this.message();
      await this.newCaptcha();
      this.show(error, false);
    }
  }

  private async load(id: string) {
    this.shop.set(null);
    this.loadError.set('');
    this.message.set('');
    this.captchaUrl.set(null);
    this.cart.set({});
    this.category.set(null);
    try {
      const s = await firstValueFrom(this.api.shop(id));
      if (this.challengeId() === id) this.shop.set(s);
    } catch (e) {
      if (this.challengeId() === id) this.loadError.set(errorText(e));
    }
  }

  /** Runs a shop call that answers with the shop. True if it worked. */
  private async call(request: () => ReturnType<ApiService['shop']>, success: string) {
    if (this.busy()) return false;
    this.busy.set(true);
    try {
      this.shop.set(await firstValueFrom(request()));
      this.show(success, true);
      return true;
    } catch (e) {
      this.show(errorText(e), false);
      return false;
    } finally {
      this.busy.set(false);
    }
  }

  private show(text: string, ok: boolean) {
    this.message.set(text);
    this.messageOk.set(ok);
  }
}
