import csv
import io
import re
import hashlib
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from typing import List, Dict, Any, Tuple, Optional
from dateutil import parser as date_parser
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.transaction import Transaction
from app.models.import_batch import ImportBatch
from app.models.category import Category
from app.schemas.import_batch import ColumnMapping, ParsedRowPreview, ImportPreviewResponse
from app.services.category_service import find_category_by_name

# Rule-based merchant to category heuristics
MERCHANT_CATEGORY_RULES = [
    (r"swiggy|zomato|mcdonald|starbucks|kfc|domino|subway|restaurant|cafe|burger|pizza", "Dining & Restaurants"),
    (r"blinkit|zepto|instamart|bigbasket|supermarket|grocery|groceries|dmart|spencer", "Groceries"),
    (r"uber|ola|rapido|metro|petrol|fuel|diesel|indian oil|hpcl|bpcl|transport", "Transportation & Fuel"),
    (r"electricity|bescom|tneb|water|gas|broadband|wifi|airtel|jio|vodafone|bill", "Utilities & Bills"),
    (r"netflix|spotify|prime video|hotstar|cinema|pvr|inox|movie|theatre|steam|playstation", "Entertainment & Leisure"),
    (r"amazon|flipkart|myntra|zara|h&m|ajio|shopping|retail", "Shopping & Retail"),
    (r"rent|landlord|housing|society|maintenance", "Rent & Housing"),
    (r"pharmacy|apollo|medplus|hospital|clinic|doctor|diagnostic|lab", "Healthcare & Medical"),
    (r"coursera|udemy|school|college|tuition|books|education", "Education"),
    (r"salon|spa|barber|grooming|parlour", "Personal Care"),
    (r"makemytrip|goibibo|cleartrip|hotel|flight|airline|indigo|air india", "Travel & Holidays"),
    (r"salary|payroll|wages|bonus", "Salary & Wages"),
    (r"dividend|zerodha|groww|upstox|mutual fund|sip|interest", "Investments & Dividends"),
    (r"transfer to|transfer from|self transfer|upi transfer|neft|imps|rtgs", "Account Transfer"),
    (r"credit card payment|billdesk|cred", "Credit Card Payment"),
]

def auto_detect_columns(headers: List[str]) -> ColumnMapping:
    """Intelligently detects column roles from header strings."""
    mapping = {
        "date_col": "",
        "description_col": "",
        "amount_col": None,
        "debit_col": None,
        "credit_col": None,
        "category_col": None,
        "account_col": None,
    }

    lower_headers = [h.strip().lower() for h in headers]

    for idx, h in enumerate(lower_headers):
        raw_h = headers[idx]
        if not mapping["date_col"] and any(term in h for term in ["date", "txn_date", "trans_date", "value_date"]):
            mapping["date_col"] = raw_h
        elif not mapping["description_col"] and any(term in h for term in ["desc", "narration", "particulars", "details", "remark", "merchant", "payee"]):
            mapping["description_col"] = raw_h
        elif not mapping["debit_col"] and any(term in h for term in ["debit", "withdrawal", "dr", "paid_out"]):
            mapping["debit_col"] = raw_h
        elif not mapping["credit_col"] and any(term in h for term in ["credit", "deposit", "cr", "paid_in"]):
            mapping["credit_col"] = raw_h
        elif not mapping["amount_col"] and any(term in h for term in ["amount", "txn_amount", "sum", "value", "inr"]):
            mapping["amount_col"] = raw_h
        elif not mapping["category_col"] and any(term in h for term in ["category", "type", "tag"]):
            mapping["category_col"] = raw_h
        elif not mapping["account_col"] and any(term in h for term in ["account", "card", "bank"]):
            mapping["account_col"] = raw_h

    # Fallbacks if not detected
    if not mapping["date_col"] and len(headers) > 0:
        mapping["date_col"] = headers[0]
    if not mapping["description_col"] and len(headers) > 1:
        mapping["description_col"] = headers[1]
    if not mapping["amount_col"] and not mapping["debit_col"] and len(headers) > 2:
        mapping["amount_col"] = headers[2]

    return ColumnMapping(**mapping)

def parse_currency_amount(val_str: Any) -> Optional[Decimal]:
    """Cleans currency strings (e.g. '₹ 1,500.50', '($45.00)', '-120.00') into Decimal."""
    if val_str is None:
        return None
    s = str(val_str).strip()
    if not s or s.lower() in ["nan", "none", "-", "null", ""]:
        return None

    # Handle parenthesis negative e.g. (100.00)
    is_negative = False
    if s.startswith("(") and s.endswith(")"):
        is_negative = True
        s = s[1:-1].strip()
    elif s.startswith("-"):
        is_negative = True
        s = s[1:].strip()

    # Remove currency symbols and formatting commas
    cleaned = re.sub(r"[^\d.]", "", s)
    if not cleaned:
        return None

    try:
        dec = Decimal(cleaned)
        return -dec if is_negative else dec
    except InvalidOperation:
        return None

def parse_date_value(val_str: Any, explicit_format: Optional[str] = None) -> Tuple[Optional[date], Optional[str]]:
    """Parses date string with ambiguity detection."""
    if not val_str:
        return None, "Empty date"
    s = str(val_str).strip()
    if not s:
        return None, "Empty date string"

    if explicit_format:
        try:
            dt = datetime.strptime(s, explicit_format)
            return dt.date(), None
        except ValueError:
            return None, f"Date does not match explicit format '{explicit_format}'"

    # Known standard patterns
    formats = [
        "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%m-%d-%Y",
        "%d.%m.%Y", "%Y/%m/%d", "%d %b %Y", "%d %B %Y", "%b %d, %Y",
        "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"
    ]
    for fmt in formats:
        try:
            dt = datetime.strptime(s, fmt)
            return dt.date(), None
        except ValueError:
            continue

    # Fallback dateutil parser
    try:
        # Default dayfirst=True for international/Indian financial formats
        dt = date_parser.parse(s, dayfirst=True)
        return dt.date(), None
    except Exception as e:
        return None, f"Unrecognized date format: {s}"

def infer_category_from_description(description: str) -> Optional[str]:
    """Applies rule-based regex to classify transaction description."""
    desc_lower = description.lower()
    for pattern, cat_name in MERCHANT_CATEGORY_RULES:
        if re.search(pattern, desc_lower):
            return cat_name
    return "Miscellaneous"

def compute_content_hash(user_id: str, txn_date: date, amount: Decimal, txn_type: str, description: str) -> str:
    """Generates a deterministic hash for duplicate detection."""
    clean_desc = re.sub(r"\s+", " ", description.strip().lower())
    payload = f"{user_id}|{txn_date.isoformat()}|{amount:.2f}|{txn_type}|{clean_desc}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

def preview_csv_content(
    content_str: str,
    mapping: ColumnMapping,
    user_id: str,
    db: Session,
    date_format: Optional[str] = None,
    max_preview_rows: int = 50
) -> ImportPreviewResponse:
    """Parses uploaded CSV and generates a preview with row validation and duplicate detection."""
    stream = io.StringIO(content_str)
    # Detect dialect
    sample = content_str[:2048]
    try:
        dialect = csv.Sniffer().sniff(sample)
    except Exception:
        dialect = csv.excel

    reader = csv.DictReader(stream, dialect=dialect)
    headers = reader.fieldnames or []

    rows: List[ParsedRowPreview] = []
    total_rows = 0
    valid_count = 0
    duplicate_count = 0
    invalid_count = 0
    detected_date_fmt: Optional[str] = None

    # Load existing content hashes for the user
    existing_hashes = set(
        h[0] for h in db.query(Transaction.content_hash).filter(Transaction.user_id == user_id).all()
    )

    for idx, row in enumerate(reader, start=1):
        total_rows += 1
        error_msg = None
        is_valid = True
        is_duplicate = False

        # 1. Date extraction
        raw_date = row.get(mapping.date_col, "")
        parsed_date, date_err = parse_date_value(raw_date, date_format)
        if date_err:
            is_valid = False
            error_msg = date_err

        # 2. Description
        raw_desc = row.get(mapping.description_col, "")
        clean_desc = raw_desc.strip() if raw_desc else ""
        if not clean_desc:
            is_valid = False
            error_msg = (error_msg + "; " if error_msg else "") + "Missing description"

        # 3. Amount and Debit/Credit
        amount_dec: Optional[Decimal] = None
        txn_type: str = "debit"

        if mapping.debit_col and mapping.credit_col:
            raw_debit = row.get(mapping.debit_col)
            raw_credit = row.get(mapping.credit_col)
            deb = parse_currency_amount(raw_debit)
            crd = parse_currency_amount(raw_credit)

            if crd and crd > 0:
                amount_dec = crd
                txn_type = "credit"
            elif deb and deb > 0:
                amount_dec = deb
                txn_type = "debit"
            elif deb and deb < 0:
                # Negative debit can be a refund
                amount_dec = abs(deb)
                txn_type = "credit"
            else:
                is_valid = False
                error_msg = (error_msg + "; " if error_msg else "") + "No debit or credit amount found"
        elif mapping.amount_col:
            raw_amt = row.get(mapping.amount_col)
            amt = parse_currency_amount(raw_amt)
            if amt is None:
                is_valid = False
                error_msg = (error_msg + "; " if error_msg else "") + "Invalid amount"
            else:
                if amt < 0:
                    amount_dec = abs(amt)
                    txn_type = "debit"
                else:
                    # Positive amount: default debit unless labeled credit in category/type
                    amount_dec = amt
                    txn_type = "credit" if "salary" in clean_desc.lower() or "deposit" in clean_desc.lower() else "debit"
        else:
            is_valid = False
            error_msg = "No amount or debit/credit column specified"

        # 4. Category
        suggested_cat = None
        if mapping.category_col and row.get(mapping.category_col):
            suggested_cat = row.get(mapping.category_col).strip()
        if not suggested_cat and clean_desc:
            suggested_cat = infer_category_from_description(clean_desc)

        # 5. Duplicate check
        if is_valid and parsed_date and amount_dec is not None:
            content_hash = compute_content_hash(user_id, parsed_date, amount_dec, txn_type, clean_desc)
            if content_hash in existing_hashes:
                is_duplicate = True
                duplicate_count += 1
            else:
                valid_count += 1
        else:
            invalid_count += 1

        if len(rows) < max_preview_rows:
            rows.append(ParsedRowPreview(
                row_number=idx,
                date=parsed_date.isoformat() if parsed_date else raw_date,
                amount=float(amount_dec) if amount_dec is not None else None,
                type=txn_type,
                description=clean_desc,
                raw_description=raw_desc,
                suggested_category=suggested_cat,
                is_valid=is_valid,
                error_message=error_msg,
                is_duplicate=is_duplicate
            ))

    return ImportPreviewResponse(
        total_rows=total_rows,
        valid_rows_count=valid_count,
        duplicate_rows_count=duplicate_count,
        invalid_rows_count=invalid_count,
        detected_date_format=detected_date_fmt,
        preview_rows=rows,
        headers=headers,
    )

def commit_csv_import(
    content_str: str,
    mapping: ColumnMapping,
    filename: str,
    user: User,
    db: Session,
    date_format: Optional[str] = None,
    skip_duplicates: bool = True
) -> ImportBatch:
    """Executes full import and commits transactions to database."""
    stream = io.StringIO(content_str)
    try:
        dialect = csv.Sniffer().sniff(content_str[:2048])
    except Exception:
        dialect = csv.excel

    reader = csv.DictReader(stream, dialect=dialect)

    # 1. Create ImportBatch container
    batch = ImportBatch(
        user_id=user.id,
        filename=filename,
        row_count=0,
        accepted_count=0,
        duplicate_count=0,
        rejected_count=0,
        status="active"
    )
    db.add(batch)
    db.flush()

    # Preload categories map for fast lookup
    all_cats = db.query(Category).filter((Category.is_system == True) | (Category.user_id == user.id)).all()
    cat_by_name = {c.name.lower(): c for c in all_cats}
    misc_cat = cat_by_name.get("miscellaneous")

    existing_hashes = set(
        h[0] for h in db.query(Transaction.content_hash).filter(Transaction.user_id == user.id).all()
    )

    transactions_to_add: List[Transaction] = []

    for row in reader:
        batch.row_count += 1

        raw_date = row.get(mapping.date_col, "")
        parsed_date, date_err = parse_date_value(raw_date, date_format)
        if date_err or not parsed_date:
            batch.rejected_count += 1
            continue

        raw_desc = row.get(mapping.description_col, "")
        clean_desc = raw_desc.strip() if raw_desc else ""
        if not clean_desc:
            batch.rejected_count += 1
            continue

        amount_dec: Optional[Decimal] = None
        txn_type: str = "debit"

        if mapping.debit_col and mapping.credit_col:
            raw_debit = row.get(mapping.debit_col)
            raw_credit = row.get(mapping.credit_col)
            deb = parse_currency_amount(raw_debit)
            crd = parse_currency_amount(raw_credit)

            if crd and crd > 0:
                amount_dec = crd
                txn_type = "credit"
            elif deb and deb > 0:
                amount_dec = deb
                txn_type = "debit"
            elif deb and deb < 0:
                amount_dec = abs(deb)
                txn_type = "credit"
            else:
                batch.rejected_count += 1
                continue
        elif mapping.amount_col:
            raw_amt = row.get(mapping.amount_col)
            amt = parse_currency_amount(raw_amt)
            if amt is None:
                batch.rejected_count += 1
                continue
            if amt < 0:
                amount_dec = abs(amt)
                txn_type = "debit"
            else:
                amount_dec = amt
                txn_type = "credit" if "salary" in clean_desc.lower() or "deposit" in clean_desc.lower() else "debit"
        else:
            batch.rejected_count += 1
            continue

        # Content hash
        content_hash = compute_content_hash(user.id, parsed_date, amount_dec, txn_type, clean_desc)
        if content_hash in existing_hashes:
            batch.duplicate_count += 1
            if skip_duplicates:
                continue

        # Category resolution
        assigned_cat_id = None
        if mapping.category_col and row.get(mapping.category_col):
            cat_name = row.get(mapping.category_col).strip().lower()
            if cat_name in cat_by_name:
                assigned_cat_id = cat_by_name[cat_name].id
        if not assigned_cat_id:
            suggested = infer_category_from_description(clean_desc)
            if suggested and suggested.lower() in cat_by_name:
                assigned_cat_id = cat_by_name[suggested.lower()].id
            elif misc_cat:
                assigned_cat_id = misc_cat.id

        account = row.get(mapping.account_col, "Primary Account") if mapping.account_col else "Primary Account"

        txn = Transaction(
            user_id=user.id,
            import_batch_id=batch.id,
            date=parsed_date,
            amount=amount_dec,
            type=txn_type,
            description=clean_desc,
            raw_description=raw_desc,
            category_id=assigned_cat_id,
            category_confirmed=False,
            is_recurring=False,
            account_name=account or "Primary Account",
            content_hash=content_hash,
        )
        transactions_to_add.append(txn)
        existing_hashes.add(content_hash)
        batch.accepted_count += 1

    db.add_all(transactions_to_add)
    db.commit()
    db.refresh(batch)
    return batch

def rollback_import_batch(batch_id: str, user: User, db: Session) -> Tuple[bool, int, str]:
    """Safely rolls back an import batch, removing all imported transactions."""
    batch = db.query(ImportBatch).filter(ImportBatch.id == batch_id, ImportBatch.user_id == user.id).first()
    if not batch:
        return False, 0, "Import batch not found or unauthorized"
    if batch.status == "rolled_back":
        return False, 0, "Batch has already been rolled back"

    deleted = db.query(Transaction).filter(
        Transaction.import_batch_id == batch_id,
        Transaction.user_id == user.id
    ).delete(synchronize_session=False)

    batch.status = "rolled_back"
    db.commit()
    return True, deleted, f"Successfully rolled back batch and deleted {deleted} transactions"
