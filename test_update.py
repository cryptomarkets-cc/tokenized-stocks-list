"""python3 -m unittest"""
import unittest
import update as u


def r(exchange, token, stock, name="Apple", volume="100", price="1.5"):
    return {"exchange": exchange, "token": token, "stock": stock, "name": name, "last_price_usd": price, "volume_24h_usd": volume, "product": "", "issuer": ""}


ROWS = [r("binance", "AAPLB", "AAPL"), r("okx", "XAAPL", "AAPL", volume="50"), r("mexc", "AAPLX", "AAPL", volume="5"), r("mexc", "AAPLON", "AAPL", volume="70"), r("bitget", "rAAPL", "AAPL", volume="", price=""), r("gate", "F|G", "FOO", name="A|B")]


class Table(unittest.TestCase):
    def test_a_stock_stands_once_with_its_tickers(self):
        table, wide = u.matrix(ROWS)
        self.assertEqual(wide, 1)
        self.assertIn("| [AAPL](https://cryptomarkets.cc/stocks/aapl) | Apple | AAPLB | XAAPL | AAPLON, AAPLX | rAAPL |", table)

    def test_page(self):
        page = u.readme(ROWS, "Dec 26, 2026")
        self.assertIn("5 crypto exchanges trade 6 tokens of 2 stocks and funds", page)
        self.assertIn("Apple is AAPLB on Binance, XAAPL on OKX, AAPLON on MEXC and rAAPL on Bitget.", page)
        self.assertIn("F\\|G", page)
        self.assertNotIn("| rAAPL | Bitget |", page)  # no volume of Bitget among the most traded


if __name__ == "__main__":
    unittest.main()
