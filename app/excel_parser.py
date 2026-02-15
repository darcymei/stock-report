"""Excel file parser for stock trading data."""

import pandas as pd
from datetime import datetime
from typing import List, Dict, Any
from .models import Transaction, TradeAction


# Column mapping: Chinese to English
COLUMN_MAPPING = {
    "日期": "date",
    "股票代码": "symbol",
    "股票名称": "name",
    "交易所": "exchange",
    "数量": "quantity",
    "单价": "price",
    "买卖标识": "action",
    "费用": "fee",
    "货币": "currency",
    "总金额": "total",
    # English column names (pass-through)
    "date": "date",
    "symbol": "symbol",
    "name": "name",
    "exchange": "exchange",
    "quantity": "quantity",
    "price": "price",
    "action": "action",
    "fee": "fee",
    "currency": "currency",
    "total": "total",
}

# Action mapping
ACTION_MAPPING = {
    "买入": TradeAction.BUY,
    "买": TradeAction.BUY,
    "BUY": TradeAction.BUY,
    "B": TradeAction.BUY,
    "卖出": TradeAction.SELL,
    "卖": TradeAction.SELL,
    "SELL": TradeAction.SELL,
    "S": TradeAction.SELL,
}


def parse_excel(file_path: str) -> List[Transaction]:
    """
    Parse Excel file and return list of Transaction objects.

    Args:
        file_path: Path to the Excel file

    Returns:
        List of Transaction objects
    """
    # Read Excel file, treating symbol as string to preserve leading zeros
    df = pd.read_excel(file_path, engine="openpyxl", dtype={"股票代码": str, "symbol": str})

    # Map column names
    df = _map_columns(df)

    # Validate required columns
    required_columns = ["date", "symbol", "name", "quantity", "price", "action"]
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    # Parse and validate each row
    transactions = []
    for idx, row in df.iterrows():
        try:
            transaction = _parse_row(row, idx)
            if transaction:
                transactions.append(transaction)
        except Exception as e:
            raise ValueError(f"Error parsing row {idx + 2}: {str(e)}")

    return transactions


def _map_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Map Chinese column names to English."""
    new_columns = {}
    for col in df.columns:
        col_str = str(col).strip()
        if col_str in COLUMN_MAPPING:
            new_columns[col] = COLUMN_MAPPING[col_str]
        else:
            new_columns[col] = col_str.lower()

    df = df.rename(columns=new_columns)
    return df


def _parse_row(row: pd.Series, idx: int) -> Transaction:
    """Parse a single row into a Transaction object."""
    # Parse date
    date_val = row.get("date")
    if pd.isna(date_val):
        raise ValueError("Date is required")

    if isinstance(date_val, str):
        date_val = pd.to_datetime(date_val)
    elif isinstance(date_val, datetime):
        pass
    else:
        date_val = pd.to_datetime(date_val)

    # Parse action
    action_val = str(row.get("action", "")).strip().upper()
    if action_val in ACTION_MAPPING:
        action = ACTION_MAPPING[action_val]
    else:
        raise ValueError(f"Invalid action: {action_val}")

    # Parse numeric values
    quantity = int(row.get("quantity", 0))
    price = float(row.get("price", 0))
    fee = float(row.get("fee", 0)) if not pd.isna(row.get("fee")) else 0.0
    total = float(row.get("total")) if not pd.isna(row.get("total")) else None

    # Parse string values
    symbol = str(row.get("symbol", "")).strip()
    name = str(row.get("name", "")).strip()
    exchange = str(row.get("exchange", "")).strip() if not pd.isna(row.get("exchange")) else ""
    currency = str(row.get("currency", "CNY")).strip() if not pd.isna(row.get("currency")) else "CNY"

    return Transaction(
        date=date_val,
        symbol=symbol,
        name=name,
        exchange=exchange,
        quantity=quantity,
        price=price,
        action=action,
        fee=fee,
        currency=currency,
        total=total,
    )


def get_sample_data() -> List[Dict[str, Any]]:
    """Return sample data format for reference."""
    return [
        {
            "日期": "2024-01-15",
            "股票代码": "600519",
            "股票名称": "贵州茅台",
            "交易所": "SH",
            "数量": 100,
            "单价": 1800.00,
            "买卖标识": "买入",
            "费用": 5.00,
            "货币": "CNY",
            "总金额": 180000.00,
        },
        {
            "日期": "2024-02-20",
            "股票代码": "600519",
            "股票名称": "贵州茅台",
            "交易所": "SH",
            "数量": 50,
            "单价": 1900.00,
            "买卖标识": "卖出",
            "费用": 3.00,
            "货币": "CNY",
            "总金额": 95000.00,
        },
    ]
