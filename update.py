"""Rebuilds README.md and data/tokenized-stocks.csv from the free CryptoMarkets table. Standard library only: python3 update.py"""
import csv
import io
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

SITE = "https://cryptomarkets.cc"
SOURCE = f"{SITE}/stocks.csv"
REPO = "https://github.com/cryptomarkets-cc/tokenized-stocks-list"
UA = f"tokenized-stocks-list/1.0 (+{REPO})"
HERE = Path(__file__).resolve().parent
CSV = HERE / "data" / "tokenized-stocks.csv"
CREDIT = f"Data: [CryptoMarkets]({SITE})"
NAMES = {"binance": "Binance", "okx": "OKX", "bybit": "Bybit", "kraken": "Kraken", "kucoin": "KuCoin", "gate": "Gate", "mexc": "MEXC", "bitget": "Bitget"}
# Who issues a line of tokens and how its tickers are made: from the issuers' and the exchanges' own pages.
PRODUCTS = [
    ("xStocks", "Backed Assets (JE) Limited", "AAPL → AAPLx, AAPLX", "https://support.kraken.com/articles/xstocks-faq"),
    ("Ondo", "Ondo Global Markets (BVI) Limited", "AAPL → AAPLon, AAPLON", "https://docs.ondo.finance/ondo-stocks/overview"),
    ("bStocks", "BTech Holdings Limited", "AAPL → AAPLB", "https://www.binance.com/en/support/faq/detail/f0c03cd6509a4085b4cce1636f16be38"),
    ("OKX Unified Tokenized Stocks", "xStocks: Backed Assets (JE) Limited", "AAPL → XAAPL", "https://www.okx.com/en-us/help/unified-tokenized-stocks"),
    ("gStocks", "Gate", "AAPL → AAPLG", "https://www.gate.com/announcements/article/100483"),
    ("rToken", "Reality", "AAPL → rAAPL", "https://www.bitget.com/academy/bitget-rtoken-faq"),
]


def fetch() -> list:
    with urllib.request.urlopen(urllib.request.Request(SOURCE, headers={"User-Agent": UA}), timeout=60) as r:
        return list(csv.DictReader(io.StringIO(r.read().decode("utf-8-sig"))))


def md(s: str) -> str:
    return s.replace("|", "\\|").replace("[", "\\[").replace("]", "\\]").replace("<", "&lt;")


def names(items: list) -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}" if items else ""


def link(stock: str) -> str:
    return f"[{md(stock)}]({SITE}/stocks/{stock.lower()})" if stock.isascii() and stock.isalnum() else md(stock)


def stocks(rows: list) -> dict:
    """stock -> exchange -> its tokens there, the most traded first"""
    out = defaultdict(lambda: defaultdict(list))
    for r in sorted(rows, key=lambda r: -float(r["volume_24h_usd"] or 0)):
        out[r["stock"]][r["exchange"]].append(r["token"])
    return out


def matrix(rows: list) -> tuple:
    """The stocks on three exchanges and more, those on the most exchanges and with the most volume first."""
    by, name, vol = stocks(rows), {r["stock"]: r["name"] for r in rows if r["name"]}, Counter()
    for r in rows:
        vol[r["stock"]] += float(r["volume_24h_usd"] or 0)
    wide = sorted((s for s in by if len(by[s]) >= 3), key=lambda s: (-len(by[s]), -vol[s], s))
    cols = [x for x in NAMES if any(x in by[s] for s in wide)]
    table = ["| Stock | Name | " + " | ".join(NAMES[x] for x in cols) + " |", "|---|---|" + "---|" * len(cols)]
    table += [f"| {link(s)} | {md(name.get(s, ''))} | " + " | ".join(", ".join(by[s].get(x, [])) for x in cols) + " |" for s in wide]
    return table, len(wide)


def readme(rows: list, now: str) -> str:
    n = Counter(r["exchange"] for r in rows)
    by = stocks(rows)
    apple = [f"{by['AAPL'][x][0]} on {NAMES[x]}" for x in ("binance", "okx", "kraken", "gate", "mexc", "bitget") if by.get("AAPL", {}).get(x)]
    table, wide = matrix(rows)
    top = [r for r in sorted(rows, key=lambda r: -float(r["volume_24h_usd"] or 0)) if r["volume_24h_usd"]][:20]
    return "\n".join([
        "# Tokenized stocks list: which exchange trades which stock token", "",
        f"As of {now}, {len(n)} crypto exchanges trade {len(rows):,} tokens of {len(by):,} stocks and funds on their spot markets: "
        + names([f"{NAMES.get(x, x)} {k:,}" for x, k in n.most_common()]) + "."
        + (f" The same share has another ticker on every exchange: Apple is {names(apple)}." if len(apple) > 1 else ""), "",
        f"A token follows the price of the share, it is not the share: no vote and no entry in the shareholders' register. Who may buy it depends on the country; Kraken and OKX, for example, do not offer them in the United States.", "",
        f"## Stocks on three exchanges and more ({wide})", "", *table, "",
        "## The most traded tokens, last 24 hours", "", "| Token | Exchange | Stock | Volume, 24 h | Last price |", "|---|---|---|---|---|",
        *[f"| {md(r['token'])} | {NAMES.get(r['exchange'], r['exchange'])} | {link(r['stock'])} {md(r['name'])} | ${float(r['volume_24h_usd']):,.0f} | {'$' + r['last_price_usd'] if r['last_price_usd'] else ''} |" for r in top], "",
        "Bitget's volumes are left out: for most of its tokens its list shows figures the size of the share's own trading in New York.", "",
        "## How to read the tickers", "", "| Product | Issuer | Ticker | Source |", "|---|---|---|---|",
        *[f"| {p} | {i} | {t} | [its own page]({u}) |" for p, i, t, u in PRODUCTS], "",
        "One token is not always one share: after a stock split a token can stand for several.", "",
        "## Data", "",
        f"[data/tokenized-stocks.csv](data/tokenized-stocks.csv) has every token: the exchange, the ticker there, the share, its name, the last price, the volume, the product and its issuer. The lists come from the exchanges' own public market data; a token counts as a stock when the exchange marks it as one. Pairs with USDT are counted, on Kraken with the dollar. A price is left out when less than $500 changed hands in 24 hours: it can be old.", "",
        "`update.py` rebuilds everything twice a day. No key needed.", "",
        "## See also", "",
        f"- [The list live]({SITE}/stocks), refreshed every half hour, with a page for every exchange and stock, in nine languages",
        "- [crypto-new-listings](https://github.com/cryptomarkets-cc/crypto-new-listings): which coins exchanges are listing now",
        "- [crypto-withdrawals-suspended](https://github.com/cryptomarkets-cc/crypto-withdrawals-suspended): coins whose deposits or withdrawals are closed now", "",
        f"{CREDIT}. The data is free to use with that visible link; the code is MIT. Not financial advice.", ""])


def main() -> None:
    rows = fetch()
    assert len(rows) > 500 and len({r["exchange"] for r in rows}) >= 6, "the table is too short, nothing is rewritten"
    CSV.parent.mkdir(exist_ok=True)
    with CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["exchange"], r["stock"], r["token"])))
    t = datetime.now(timezone.utc)
    (HERE / "README.md").write_text(readme(rows, f"{t:%b} {t.day}, {t.year}"), encoding="utf-8")
    print(len(rows), "tokens", Counter(r["exchange"] for r in rows))


if __name__ == "__main__":
    main()
