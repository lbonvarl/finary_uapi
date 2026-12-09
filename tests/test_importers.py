import json
import subprocess
import sys

from pathlib import Path

import pytest

from finary_uapi.importers.cryptocom import import_cc_csv
from finary_uapi.importers.nexo import import_nexo_csv

from finary_uapi.importers.crowdlending_generic_csv import (
    import_crowdlending_generic_csv,
)
from finary_uapi.importers.crypto_generic_csv import import_crypto_generic_csv
from finary_uapi.importers.stocks_generic_csv import import_stocks_generic_csv

DATA = Path(__file__).parent / "data"


def test_stock_sample_preserves_currency() -> None:
    stocks = import_stocks_generic_csv(str(DATA / "stocks.csv"))
    assert len(stocks) == 2
    assert stocks[0] == {
        "isin_code": "FR0000120271",
        "description": "TotalEnergies",
        "quantity": "100",
        "price": "44.05",
        "currency": "EUR",
    }


def test_crowdlending_sample_preserves_fields() -> None:
    projects = import_crowdlending_generic_csv(str(DATA / "crowdlendings.csv"))
    assert len(projects) == 2
    assert projects[0] == {
        "account_name": "Platform1",
        "name": "chateau o",
        "start_date": "2023-12-25",
        "month_duration": "12",
        "annual_yield": "8",
        "initial_investment": "10000",
        "current_price": "10000",
        "currency_code": "EUR",
    }


def test_crypto_sample_preserves_quantities() -> None:
    assert import_crypto_generic_csv(str(DATA / "cryptos.csv")) == {
        "BTC": {"quantity": 15, "price": 2000},
        "ETH": {"quantity": 1.3, "price": 1234.56656},
    }


def test_crypto_duplicate_rows_use_weighted_unit_price(tmp_path: Path) -> None:
    filename = tmp_path / "crypto.csv"
    filename.write_text(
        "\ufeff\nCode,Quantity,Price\nBTC,2,100\n\nBTC,3,200\n", encoding="utf-8"
    )

    assert import_crypto_generic_csv(str(filename)) == {
        "BTC": {"quantity": 5, "price": 160}
    }


def test_crypto_rows_with_zero_net_quantity_are_omitted(tmp_path: Path) -> None:
    filename = tmp_path / "crypto.csv"
    filename.write_text("BTC,2,100\nBTC,-2,100\nETH,1,25\n", encoding="utf-8")

    assert import_crypto_generic_csv(str(filename)) == {
        "ETH": {"quantity": 1, "price": 25}
    }


def test_headerless_stocks_keep_first_record_and_quoted_commas(tmp_path: Path) -> None:
    filename = tmp_path / "stocks.csv"
    filename.write_text('BY0000000001,"Company, Class A",2,3.2,EUR\n', encoding="utf-8")

    assert (
        import_stocks_generic_csv(str(filename))[0]["description"] == "Company, Class A"
    )


@pytest.mark.parametrize("contents", ["", "\n", "code,quantity,price\n"])
def test_empty_crypto_file(tmp_path: Path, contents: str) -> None:
    filename = tmp_path / "crypto.csv"
    filename.write_text(contents, encoding="utf-8")

    assert import_crypto_generic_csv(str(filename)) == {}


@pytest.mark.parametrize(
    "contents, error",
    [
        ("BTC,1", "expected at least 3 columns"),
        ("BTC,one,3", "expected numeric quantity and unit price"),
        ("BTC,1,nan", "expected a code and finite quantity and price"),
        ("BTC,inf,3", "expected a code and finite quantity and price"),
        (",1,3", "expected a code and finite quantity and price"),
        ('BTC,"1', "unexpected end of data"),
    ],
)
def test_invalid_crypto_row_reports_file_and_line(
    tmp_path: Path, contents: str, error: str
) -> None:
    filename = tmp_path / "crypto.csv"
    filename.write_text(f"code,quantity,price\n{contents}", encoding="utf-8")

    with pytest.raises(ValueError, match=f"crypto[.]csv:2: {error}"):
        import_crypto_generic_csv(str(filename))


@pytest.mark.parametrize(
    "load, header, row",
    [
        (
            import_cc_csv,
            "Timestamp,Description,Currency,Amount,To Currency,To Amount,"
            "Native Currency,Native Amount,Native Amount USD,Transaction Kind",
            '2026-01-01,"Bought, paid in EUR",EUR,10,BTC,2,EUR,10,12,viban_purchase',
        ),
        (
            import_nexo_csv,
            "Transaction,Type,Input Currency,Input Amount,Output Currency,Output Amount,USD Equivalent,Details",
            'id,Exchange,EURX,-10,BTC,2,12,"Bought, paid in EUR"',
        ),
    ],
)
def test_provider_csv_respects_quoted_fields(
    load, header, row, tmp_path: Path, capsys
) -> None:
    filename = tmp_path / "export.csv"
    filename.write_text(f"\ufeff{header}\n{row}\n\n", encoding="utf-8")

    assert load(str(filename))["BTC"] == {"quantity": 2, "price": 5}
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("load", [import_cc_csv, import_nexo_csv])
def test_provider_import_accepts_empty_file(load, tmp_path: Path) -> None:
    filename = tmp_path / "export.csv"
    filename.touch()

    assert load(str(filename)) == {}


@pytest.mark.parametrize("split_staking", [False, True])
def test_cryptocom_staking_transfers_do_not_change_total_holdings(
    split_staking: bool, tmp_path: Path
) -> None:
    filename = tmp_path / "cryptocom.csv"
    filename.write_text(
        "Timestamp,Description,Currency,Amount,To Currency,To Amount,"
        "Native Currency,Native Amount,Native Amount USD,Transaction Kind\n"
        "2026-01-03,Unlocked,CRO,1,,,EUR,0,0,lockup_unlock\n"
        "2026-01-02,Locked,CRO,-4,,,EUR,0,0,lockup_lock\n"
        "2026-01-01,Bought,EUR,20,CRO,10,EUR,20,20,viban_purchase\n",
        encoding="utf-8",
    )

    holdings = import_cc_csv(str(filename), diff_stacked=split_staking)
    if split_staking:
        assert holdings == {
            "CRO": {"quantity": 7, "price": 2},
            "CRO (stacked)": {"quantity": 3, "price": 2},
        }
    else:
        assert holdings == {"CRO": {"quantity": 10, "price": 2}}


def test_nexo_import_handles_withdrawals_and_skips_unknown_operations(
    tmp_path: Path,
) -> None:
    filename = tmp_path / "nexo.csv"
    filename.write_text(
        "Transaction,Type,Input Currency,Input Amount,Output Currency,Output Amount,USD Equivalent,Details\n"
        "4,Unknown,BTC,999,BTC,999,0,Ignored\n"
        "3,Withdrawal,BTC,2,BTC,2,0,Withdrawal\n"
        "2,Interest,BTC,1,BTC,1,0,Interest\n"
        "1,Top up Crypto,BTC,2,BTC,2,0,Deposit\n",
        encoding="utf-8",
    )

    assert import_nexo_csv(str(filename)) == {"BTC": {"quantity": 1, "price": 0}}


@pytest.mark.parametrize("sold", [4, 10])
def test_cryptocom_exchange_transfers_cost_basis(tmp_path: Path, sold: int) -> None:
    filename = tmp_path / "cryptocom.csv"
    filename.write_text(
        "Timestamp,Description,Currency,Amount,To Currency,To Amount,"
        "Native Currency,Native Amount,Native Amount USD,Transaction Kind\n"
        f"2026-01-03,Exchange,CRO,-{sold},ETH,2,EUR,0,0,crypto_exchange\n"
        f"2026-01-02,Hold,CRO,-{sold},,,EUR,0,0,trading.limit_order.crypto_wallet.fund_lock\n"
        "2026-01-01,Bought,EUR,20,CRO,10,EUR,20,20,viban_purchase\n",
        encoding="utf-8",
    )

    holdings = import_cc_csv(str(filename))

    assert holdings["ETH"] == {"quantity": 2, "price": sold}
    if sold == 10:
        assert "CRO" not in holdings
    else:
        assert holdings["CRO"] == {"quantity": 10 - sold, "price": 2}
    assert sum(line["quantity"] * line["price"] for line in holdings.values()) == 20


def test_cryptocom_exchange_rejects_zero_received_amount(tmp_path: Path) -> None:
    filename = tmp_path / "cryptocom.csv"
    filename.write_text(
        "Timestamp,Description,Currency,Amount,To Currency,To Amount,"
        "Native Currency,Native Amount,Native Amount USD,Transaction Kind\n"
        "2026-01-02,Exchange,CRO,-4,ETH,0,EUR,0,0,crypto_exchange\n"
        "2026-01-01,Bought,EUR,20,CRO,10,EUR,20,20,viban_purchase\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="nonzero received amount"):
        import_cc_csv(str(filename))


@pytest.mark.parametrize("split_staking", [False, True])
def test_cryptocom_compound_rewards_count_once(
    tmp_path: Path, split_staking: bool
) -> None:
    filename = tmp_path / "cryptocom.csv"
    filename.write_text(
        "Timestamp,Description,Currency,Amount,To Currency,To Amount,"
        "Native Currency,Native Amount,Native Amount USD,Transaction Kind\n"
        "2026-01-03,Reward,CRO,2,,,EUR,0,0,finance.lockup.dpos_compound_interest.crypto_wallet\n"
        "2026-01-02,Locked,CRO,-4,,,EUR,0,0,lockup_lock\n"
        "2026-01-01,Bought,EUR,24,CRO,10,EUR,24,24,viban_purchase\n",
        encoding="utf-8",
    )

    holdings = import_cc_csv(str(filename), diff_stacked=split_staking)

    if split_staking:
        assert holdings == {
            "CRO": {"quantity": 6, "price": 2},
            "CRO (stacked)": {"quantity": 6, "price": 2},
        }
    else:
        assert holdings == {"CRO": {"quantity": 12, "price": 2}}


@pytest.mark.parametrize(
    "kind,signed_input",
    [
        ("Exchange To Withdraw", 2),
        ("Credit Card Fiatx Exchange To Withdraw", 2),
        ("Manual Sell Order", -2),
    ],
)
def test_nexo_outflow_uses_input_currency(
    tmp_path: Path, kind: str, signed_input: int
) -> None:
    filename = tmp_path / "nexo.csv"
    filename.write_text(
        "Transaction,Type,Input Currency,Input Amount,Output Currency,Output Amount,USD Equivalent,Details\n"
        f"2,{kind},BTC,{signed_input},EURX,100,100,Outflow\n"
        "1,Top up Crypto,BTC,2,BTC,2,0,Deposit\n",
        encoding="utf-8",
    )

    assert import_nexo_csv(str(filename)) == {}


def test_nexo_crypto_exchange_and_zero_rows(tmp_path: Path) -> None:
    filename = tmp_path / "nexo.csv"
    filename.write_text(
        "Transaction,Type,Input Currency,Input Amount,Output Currency,Output Amount,USD Equivalent,Details\n"
        "4,Top up Crypto,SOL,0,SOL,0,0,Zero deposit\n"
        "3,Exchange,BTC,0,ETH,1,0,Free credit\n"
        "2,Exchange,BTC,-2,ETH,3,100,Exchange\n"
        "1,Top up Crypto,BTC,2,BTC,2,0,Deposit\n",
        encoding="utf-8",
    )

    assert import_nexo_csv(str(filename)) == {"ETH": {"quantity": 4, "price": 0}}


def test_cryptocom_deposit_without_purchase_has_no_cost_basis(tmp_path: Path) -> None:
    filename = tmp_path / "cryptocom.csv"
    filename.write_text(
        "Timestamp,Description,Currency,Amount,To Currency,To Amount,"
        "Native Currency,Native Amount,Native Amount USD,Transaction Kind\n"
        "2026-01-01,Deposit,BTC,2,,,EUR,100,100,crypto_deposit\n",
        encoding="utf-8",
    )

    assert import_cc_csv(str(filename)) == {"BTC": {"quantity": 2, "price": 0}}


@pytest.mark.parametrize(
    "module, filename, content, key, expected",
    [
        (
            "crypto_generic_csv",
            "cryptos.csv",
            None,
            "BTC",
            {"quantity": 15, "price": 2000},
        ),
        ("stocks_generic_csv", "stocks.csv", None, "currency", "EUR"),
        (
            "crowdlending_generic_csv",
            "crowdlendings.csv",
            None,
            "account_name",
            "Platform1",
        ),
        (
            "cryptocom",
            "crypto-com.csv",
            "Timestamp,Description,Currency,Amount,To Currency,To Amount,"
            "Native Currency,Native Amount,Native Amount USD,Transaction Kind\n"
            "2026-01-01,Bought,EUR,10,BTC,2,EUR,10,10,viban_purchase\n",
            "BTC",
            {"quantity": 2, "price": 5},
        ),
        (
            "nexo",
            "nexo.csv",
            "Transaction,Type,Input Currency,Input Amount,Output Currency,Output Amount,USD Equivalent,Details\n"
            "id,Exchange,EURX,-10,BTC,2,10,Purchase\n",
            "BTC",
            {"quantity": 2, "price": 5},
        ),
    ],
)
def test_importer_module_prints_json(
    module, filename, content, key, expected, tmp_path: Path
) -> None:
    source = DATA / filename
    if content is not None:
        source = tmp_path / filename
        source.write_text(content, encoding="utf-8")

    result = subprocess.run(
        [sys.executable, "-m", f"finary_uapi.importers.{module}", str(source)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )

    payload = json.loads(result.stdout)
    record = payload[0] if isinstance(payload, list) else payload
    assert record[key] == expected
