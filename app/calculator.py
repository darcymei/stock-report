"""Stock profit calculation module with FIFO and Weighted Average methods."""

from collections import defaultdict
from datetime import datetime
from typing import List, Optional, Dict, Tuple
from dataclasses import dataclass, field
from .models import Transaction, TradeAction, StockProfit, CalculationResult


@dataclass
class HoldingLot:
    """A single lot of stock holding (for FIFO)."""
    quantity: int
    price: float
    date: datetime
    fee_per_share: float = 0.0


@dataclass
class StockHolding:
    """Stock holding state for calculations."""
    symbol: str
    name: str
    currency: str
    lots: List[HoldingLot] = field(default_factory=list)  # For FIFO
    total_quantity: int = 0  # For weighted average
    total_cost: float = 0.0  # For weighted average
    realized_profit: float = 0.0
    total_fee: float = 0.0
    total_buy_quantity: int = 0
    total_sell_quantity: int = 0
    total_buy_amount: float = 0.0
    total_sell_amount: float = 0.0


def calculate_profit(
    transactions: List[Transaction],
    method: str = "fifo",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> CalculationResult:
    """
    Calculate realized profit from transactions.

    Args:
        transactions: List of all transactions
        method: 'fifo' or 'weighted_avg'
        start_date: Filter transactions from this date (inclusive)
        end_date: Filter transactions until this date (inclusive)

    Returns:
        CalculationResult with profit breakdown by stock
    """
    # Sort transactions by date
    sorted_transactions = sorted(transactions, key=lambda t: t.date)

    # Parse date filters
    start_dt = datetime.strptime(start_date, "%Y-%m-%d") if start_date else None
    end_dt = datetime.strptime(end_date, "%Y-%m-%d") if end_date else None
    if end_dt:
        end_dt = end_dt.replace(hour=23, minute=59, second=59)

    # Group by stock symbol and currency
    holdings: Dict[Tuple[str, str], StockHolding] = {}

    for txn in sorted_transactions:
        key = (txn.symbol, txn.currency)

        # Initialize holding if not exists
        if key not in holdings:
            holdings[key] = StockHolding(
                symbol=txn.symbol,
                name=txn.name,
                currency=txn.currency,
            )

        holding = holdings[key]

        # Check if transaction is within date range for profit calculation
        in_range = True
        if start_dt and txn.date < start_dt:
            in_range = False
        if end_dt and txn.date > end_dt:
            in_range = False

        # Process transaction based on method
        if method == "fifo":
            _process_fifo(holding, txn, in_range)
        else:
            _process_weighted_avg(holding, txn, in_range)

    # Build results
    stocks = []
    total_profit = 0.0
    total_fee = 0.0
    transaction_count = len([t for t in sorted_transactions if _in_date_range(t, start_dt, end_dt)])

    for holding in holdings.values():
        remaining_qty = sum(lot.quantity for lot in holding.lots) if method == "fifo" else holding.total_quantity
        remaining_cost = (
            sum(lot.quantity * lot.price for lot in holding.lots) if method == "fifo" else holding.total_cost
        )

        stock_profit = StockProfit(
            symbol=holding.symbol,
            name=holding.name,
            currency=holding.currency,
            total_buy_quantity=holding.total_buy_quantity,
            total_sell_quantity=holding.total_sell_quantity,
            total_buy_amount=holding.total_buy_amount,
            total_sell_amount=holding.total_sell_amount,
            total_fee=holding.total_fee,
            realized_profit=holding.realized_profit,
            remaining_quantity=remaining_qty,
            remaining_cost=remaining_cost,
        )
        stocks.append(stock_profit)
        total_profit += holding.realized_profit
        total_fee += holding.total_fee

    # Sort by symbol
    stocks.sort(key=lambda s: s.symbol)

    return CalculationResult(
        method=method,
        start_date=start_date,
        end_date=end_date,
        stocks=stocks,
        total_realized_profit=total_profit,
        total_fee=total_fee,
        transaction_count=transaction_count,
    )


def _in_date_range(txn: Transaction, start_dt: Optional[datetime], end_dt: Optional[datetime]) -> bool:
    """Check if transaction is within date range."""
    if start_dt and txn.date < start_dt:
        return False
    if end_dt and txn.date > end_dt:
        return False
    return True


def _process_fifo(holding: StockHolding, txn: Transaction, in_range: bool):
    """
    Process transaction using FIFO method.

    FIFO (First In, First Out): Oldest shares are sold first.
    """
    if txn.action == TradeAction.BUY:
        # Add new lot to the queue
        # If total is provided, it already includes the fee - calculate effective price
        # If not provided, store price and fee separately
        if txn.total is not None:
            effective_price = txn.total / txn.quantity  # Total cost per share (includes fee)
            fee_per_share = 0  # Fee already in price
        else:
            effective_price = txn.price
            fee_per_share = txn.fee / txn.quantity if txn.quantity > 0 else 0

        lot = HoldingLot(
            quantity=txn.quantity,
            price=effective_price,
            date=txn.date,
            fee_per_share=fee_per_share,
        )
        holding.lots.append(lot)

        if in_range:
            holding.total_buy_quantity += txn.quantity
            holding.total_buy_amount += txn.total or (txn.quantity * txn.price + txn.fee)
            holding.total_fee += txn.fee

    else:  # SELL
        sell_quantity = txn.quantity
        sell_price = txn.price
        # If total is provided, it's the net amount (fee already deducted)
        # If not provided, calculate gross and subtract fee
        if txn.total is not None:
            sell_total = txn.total  # Net amount, fee already included
            sell_fee = 0  # Don't subtract fee again
        else:
            sell_total = sell_quantity * sell_price
            sell_fee = txn.fee
        cost_basis = 0.0
        buy_fee = 0.0

        # Remove shares from oldest lots first
        remaining_qty = sell_quantity
        while remaining_qty > 0 and holding.lots:
            lot = holding.lots[0]

            if lot.quantity <= remaining_qty:
                # Use entire lot
                cost_basis += lot.quantity * lot.price
                buy_fee += lot.quantity * lot.fee_per_share
                remaining_qty -= lot.quantity
                holding.lots.pop(0)
            else:
                # Use partial lot
                cost_basis += remaining_qty * lot.price
                buy_fee += remaining_qty * lot.fee_per_share
                lot.quantity -= remaining_qty
                remaining_qty = 0

        if in_range:
            # Calculate realized profit
            profit = sell_total - cost_basis - sell_fee - buy_fee
            holding.realized_profit += profit
            holding.total_sell_quantity += sell_quantity
            holding.total_sell_amount += sell_total
            holding.total_fee += txn.fee


def _process_weighted_avg(holding: StockHolding, txn: Transaction, in_range: bool):
    """
    Process transaction using Weighted Average Cost method.

    Average cost is recalculated with each purchase.
    """
    if txn.action == TradeAction.BUY:
        # Update average cost
        # If total is provided, it already includes the fee
        # If not provided, calculate as quantity * price + fee
        if txn.total is not None:
            buy_cost = txn.total  # Already includes fee
        else:
            buy_cost = txn.quantity * txn.price + txn.fee
        holding.total_cost += buy_cost
        holding.total_quantity += txn.quantity

        if in_range:
            holding.total_buy_quantity += txn.quantity
            holding.total_buy_amount += txn.total or (txn.quantity * txn.price + txn.fee)
            holding.total_fee += txn.fee

    else:  # SELL
        if holding.total_quantity <= 0:
            # Selling without holdings (short selling not supported)
            return

        # Calculate average cost per share
        avg_cost = holding.total_cost / holding.total_quantity

        sell_quantity = txn.quantity
        # If total is provided, it's the net amount (fee already deducted)
        # If not provided, calculate gross and subtract fee
        if txn.total is not None:
            sell_total = txn.total  # Net amount, fee already included
            sell_fee = 0  # Don't subtract fee again
        else:
            sell_total = sell_quantity * txn.price
            sell_fee = txn.fee
        cost_basis = sell_quantity * avg_cost

        if in_range:
            # Calculate realized profit
            profit = sell_total - cost_basis - sell_fee
            holding.realized_profit += profit
            holding.total_sell_quantity += sell_quantity
            holding.total_sell_amount += sell_total
            holding.total_fee += txn.fee

        # Reduce holdings
        holding.total_quantity -= sell_quantity
        holding.total_cost -= cost_basis

        # Prevent negative values due to floating point errors
        if holding.total_quantity <= 0:
            holding.total_quantity = 0
            holding.total_cost = 0.0
