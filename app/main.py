"""FastAPI main application for stock profit calculation."""

import os
import uuid
from datetime import datetime
from typing import Optional, List
from fastapi import FastAPI, File, UploadFile, HTTPException, Request, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .models import Transaction, CalculationRequest, CalculationResult
from .excel_parser import parse_excel, get_sample_data
from .calculator import calculate_profit

# Create FastAPI app
app = FastAPI(
    title="股票交易收益计算器",
    description="上传Excel交易数据，计算已实现收益",
    version="1.0.0",
)

# Configure paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")

# Ensure upload directory exists
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Mount static files
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Configure templates
templates = Jinja2Templates(directory=TEMPLATE_DIR)

# In-memory storage for current session transactions
current_transactions: List[Transaction] = []
current_filename: str = ""


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Render main page."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """
    Upload Excel file and parse transactions.

    Returns parsed transaction count and summary.
    """
    global current_transactions, current_filename

    # Validate file type
    if not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Please upload an Excel file (.xlsx or .xls)",
        )

    # Save file temporarily
    file_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{file_id}_{file.filename}")

    try:
        # Write file to disk
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)

        # Parse Excel file
        transactions = parse_excel(file_path)
        current_transactions = transactions
        current_filename = file.filename

        # Get summary statistics
        symbols = set(t.symbol for t in transactions)
        date_range = {
            "min": min(t.date for t in transactions).strftime("%Y-%m-%d"),
            "max": max(t.date for t in transactions).strftime("%Y-%m-%d"),
        } if transactions else None

        return {
            "success": True,
            "message": f"Successfully parsed {len(transactions)} transactions",
            "data": {
                "filename": file.filename,
                "transaction_count": len(transactions),
                "stock_count": len(symbols),
                "symbols": sorted(list(symbols)),
                "date_range": date_range,
            },
        }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")
    finally:
        # Clean up temporary file
        if os.path.exists(file_path):
            os.remove(file_path)


@app.post("/api/calculate")
async def calculate(request: CalculationRequest):
    """
    Calculate profit based on uploaded transactions.

    Parameters:
        method: 'fifo' or 'weighted_avg'
        start_date: Optional start date filter (YYYY-MM-DD)
        end_date: Optional end date filter (YYYY-MM-DD)
    """
    global current_transactions

    if not current_transactions:
        raise HTTPException(
            status_code=400,
            detail="No transactions loaded. Please upload an Excel file first.",
        )

    # Validate method
    if request.method not in ("fifo", "weighted_avg"):
        raise HTTPException(
            status_code=400,
            detail="Invalid method. Use 'fifo' or 'weighted_avg'.",
        )

    try:
        result = calculate_profit(
            transactions=current_transactions,
            method=request.method,
            start_date=request.start_date,
            end_date=request.end_date,
        )

        return {
            "success": True,
            "data": result.model_dump(),
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Calculation error: {str(e)}")


@app.get("/api/transactions")
async def get_transactions(
    symbol: Optional[str] = Query(None, description="Filter by stock symbol"),
    start_date: Optional[str] = Query(None, description="Filter from date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="Filter to date (YYYY-MM-DD)"),
):
    """Get list of uploaded transactions with optional filters."""
    global current_transactions

    if not current_transactions:
        return {
            "success": True,
            "data": [],
            "count": 0,
        }

    filtered = current_transactions

    # Apply filters
    if symbol:
        filtered = [t for t in filtered if t.symbol == symbol]

    if start_date:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        filtered = [t for t in filtered if t.date >= start_dt]

    if end_date:
        end_dt = datetime.strptime(end_date, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
        filtered = [t for t in filtered if t.date <= end_dt]

    # Sort by date
    filtered = sorted(filtered, key=lambda t: t.date)

    return {
        "success": True,
        "data": [t.model_dump() for t in filtered],
        "count": len(filtered),
    }


@app.get("/api/summary")
async def get_summary():
    """Get summary of uploaded data."""
    global current_transactions, current_filename

    if not current_transactions:
        return {
            "success": True,
            "data": None,
        }

    # Calculate summary
    symbols = {}
    for t in current_transactions:
        if t.symbol not in symbols:
            symbols[t.symbol] = {
                "symbol": t.symbol,
                "name": t.name,
                "buy_count": 0,
                "sell_count": 0,
                "total_buy_amount": 0.0,
                "total_sell_amount": 0.0,
            }
        if t.action.value == "BUY":
            symbols[t.symbol]["buy_count"] += 1
            symbols[t.symbol]["total_buy_amount"] += t.total or (t.quantity * t.price)
        else:
            symbols[t.symbol]["sell_count"] += 1
            symbols[t.symbol]["total_sell_amount"] += t.total or (t.quantity * t.price)

    return {
        "success": True,
        "data": {
            "filename": current_filename,
            "transaction_count": len(current_transactions),
            "stock_count": len(symbols),
            "stocks": list(symbols.values()),
            "date_range": {
                "min": min(t.date for t in current_transactions).strftime("%Y-%m-%d"),
                "max": max(t.date for t in current_transactions).strftime("%Y-%m-%d"),
            },
        },
    }


@app.get("/api/sample")
async def get_sample():
    """Get sample Excel data format."""
    return {
        "success": True,
        "columns": [
            {"name": "日期", "english": "date", "type": "datetime", "required": True},
            {"name": "股票代码", "english": "symbol", "type": "string", "required": True},
            {"name": "股票名称", "english": "name", "type": "string", "required": True},
            {"name": "交易所", "english": "exchange", "type": "string", "required": False},
            {"name": "数量", "english": "quantity", "type": "int", "required": True},
            {"name": "单价", "english": "price", "type": "float", "required": True},
            {"name": "买卖标识", "english": "action", "type": "BUY/SELL", "required": True},
            {"name": "费用", "english": "fee", "type": "float", "required": False},
            {"name": "货币", "english": "currency", "type": "string", "required": False},
            {"name": "总金额", "english": "total", "type": "float", "required": False},
        ],
        "sample_data": get_sample_data(),
    }
