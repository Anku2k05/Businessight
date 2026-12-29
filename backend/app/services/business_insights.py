
import re
from uuid import UUID, uuid4

import pandas as pd
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.storage import UPLOAD_DIR, CLEANED_DIR
from app.models.business_insight_analysis import BusinessInsightAnalysis
from app.models.cleaned_dataset import CleanedDataset
from app.services.dataset import get_dataset_by_id
from app.services.analytics import _read_dataset
from app.services.gemini_service import explain_findings


METRIC_SYNONYMS = {
    "revenue": ("revenue", "sales", "sale", "amount", "turnover"),
    "profit": ("profit", "margin", "income"),
    "quantity": ("quantity", "qty", "units", "volume"),
    "orders": ("orders", "order count", "number of orders"),
    "cost": ("cost", "expense", "spend"),
}

TIME_HINTS = (
    "date",
    "time",
    "month",
    "year",
    "quarter",
    "week",
    "day",
    "period",
)

MONTHS = {
    "january": 1,
    "jan": 1,
    "february": 2,
    "feb": 2,
    "march": 3,
    "mar": 3,
    "april": 4,
    "apr": 4,
    "may": 5,
    "june": 6,
    "jun": 6,
    "july": 7,
    "jul": 7,
    "august": 8,
    "aug": 8,
    "september": 9,
    "sep": 9,
    "sept": 9,
    "october": 10,
    "oct": 10,
    "november": 11,
    "nov": 11,
    "december": 12,
    "dec": 12,
}


def _norm(value: str) -> str:
    return re.sub(
        r"[^a-z0-9]+",
        " ",
        str(value).lower(),
    ).strip()


def _choose_metric(
    df: pd.DataFrame,
    question: str,
) -> str:

    numeric = df.select_dtypes(
        include="number"
    ).columns.tolist()

    if not numeric:
        raise HTTPException(
            400,
            "This dataset has no numeric columns to analyze.",
        )

    q = _norm(question)

    for col in numeric:
        name = _norm(col)

        if name and re.search(
            rf"\b{re.escape(name)}\b",
            q,
        ):
            return col

    for metric, synonyms in METRIC_SYNONYMS.items():

        if any(
            re.search(
                rf"\b{re.escape(word)}\b",
                q,
            )
            for word in synonyms
        ):

            for col in numeric:
                col_name = _norm(col)

                if any(
                    word in col_name
                    for word in synonyms
                ) or metric in col_name:

                    return col

    if len(numeric) == 1:
        return numeric[0]

    raise HTTPException(
        status_code=422,
        detail={
            "message": (
                "I could not identify which numeric "
                "metric to analyze."
            ),
            "numeric_columns": [
                str(c) for c in numeric
            ],
            "hint": (
                "Mention a metric such as revenue, profit, "
                "quantity, or a column name."
            ),
        },
    )


def _safe_number(value) -> float:

    if pd.isna(value):
        return 0.0

    return float(value)


def _pct(
    value: float,
    baseline: float,
):

    if baseline == 0:
        return None

    return round(
        (value - baseline) / abs(baseline) * 100,
        2,
    )


def _categorical_columns(
    df: pd.DataFrame,
    metric: str,
) -> list[str]:

    cols = []

    for col in df.columns:

        if col == metric:
            continue

        if pd.api.types.is_numeric_dtype(df[col]):
            continue

        count = df[col].nunique(dropna=True)

        if 2 <= count <= 50:
            cols.append(col)

    return cols


# ---------------------------------------------------------
# GENERAL DIMENSION FINDINGS
# ---------------------------------------------------------

def _dimension_findings(
    df: pd.DataFrame,
    metric: str,
    dimension: str,
) -> list[dict]:

    grouped = (
        df.groupby(
            dimension,
            dropna=False,
        )[metric]
        .sum()
        .sort_values(ascending=False)
    )

    if len(grouped) < 2:
        return []

    baseline = _safe_number(grouped.mean())

    top_positions = list(
        range(min(3, len(grouped)))
    )

    bottom_positions = list(
        range(
            max(0, len(grouped) - 3),
            len(grouped),
        )
    )

    positions = list(
        dict.fromkeys(
            top_positions + bottom_positions
        )
    )

    findings = []

    for pos in positions:

        group = grouped.index[pos]

        value = _safe_number(
            grouped.iloc[pos]
        )

        findings.append(
            {
                "dimension": str(dimension),
                "group": str(group),
                "metric_value": round(value, 2),
                "comparison_value": round(baseline, 2),
                "difference_percent": _pct(
                    value,
                    baseline,
                ),
                "explanation": (
                    f"{group} totals {value:.2f} "
                    f"for {metric}; the average across "
                    f"groups is {baseline:.2f}."
                ),
            }
        )

    return findings


# ---------------------------------------------------------
# GENERAL TIME FINDINGS
# ---------------------------------------------------------

def _time_findings(
    df: pd.DataFrame,
    metric: str,
    column: str,
) -> list[dict]:

    parsed = pd.to_datetime(
        df[column],
        errors="coerce",
    )

    work = pd.DataFrame(
        {
            "date": parsed,
            "value": df[metric],
        }
    ).dropna()

    if len(work) < 2:
        return []

    work["period"] = (
        work["date"]
        .dt.to_period("M")
        .astype(str)
    )

    grouped = (
        work.groupby("period")["value"]
        .sum()
        .sort_index()
    )

    if len(grouped) < 2:
        return []

    findings = []

    for i in range(1, len(grouped)):

        previous = _safe_number(
            grouped.iloc[i - 1]
        )

        current = _safe_number(
            grouped.iloc[i]
        )

        change = current - previous

        direction = (
            "increased"
            if change >= 0
            else "declined"
        )

        findings.append(
            {
                "dimension": str(column),
                "group": str(grouped.index[i]),
                "metric_value": round(current, 2),
                "comparison_value": round(previous, 2),
                "difference_percent": _pct(
                    current,
                    previous,
                ),
                "explanation": (
                    f"{metric} {direction} from "
                    f"{grouped.index[i - 1]} "
                    f"({previous:.2f}) to "
                    f"{grouped.index[i]} "
                    f"({current:.2f})."
                ),
            }
        )

    return findings[-8:]


# ---------------------------------------------------------
# QUESTION UNDERSTANDING
# ---------------------------------------------------------

def _find_dimension_column(
    df: pd.DataFrame,
    dimension_name: str,
) -> str | None:

    target = _norm(dimension_name)

    for col in df.columns:

        col_name = _norm(col)

        if col_name == target:
            return col

    for col in df.columns:

        col_name = _norm(col)

        if target in col_name:
            return col

    return None


def _extract_category_value(
    df: pd.DataFrame,
    column: str,
    question: str,
) -> str | None:

    question_norm = _norm(question)

    values = (
        df[column]
        .dropna()
        .astype(str)
        .unique()
        .tolist()
    )

    # Prefer longer values to avoid partial matching.
    values.sort(
        key=lambda value: len(_norm(value)),
        reverse=True,
    )

    for value in values:

        value_norm = _norm(value)

        if not value_norm:
            continue

        if re.search(
            rf"\b{re.escape(value_norm)}\b",
            question_norm,
        ):
            return value

    return None


def _extract_periods(
    question: str,
) -> list[str]:

    q = question.lower()

    periods = []

    # Match YYYY-MM format.
    iso_periods = re.findall(
        r"\b(20\d{2})-(0[1-9]|1[0-2])\b",
        q,
    )

    for year, month in iso_periods:
        periods.append(
            f"{year}-{month}"
        )

    # Match month name + year, e.g. January 2026.
    for month_name, month_number in MONTHS.items():

        pattern = (
            rf"\b{re.escape(month_name)}"
            rf"\s+(20\d{{2}})\b"
        )

        matches = re.findall(
            pattern,
            q,
        )

        for year in matches:
            periods.append(
                f"{year}-{month_number:02d}"
            )

    # Preserve order and remove duplicates.
    periods = list(dict.fromkeys(periods))

    return periods


# ---------------------------------------------------------
# TARGETED PRODUCT / REGION / PERIOD COMPARISON
# ---------------------------------------------------------

def _targeted_analysis(
    df: pd.DataFrame,
    metric: str,
    question: str,
) -> tuple[list[dict], dict]:

    q = _norm(question)

    targeted_findings = []

    filters = {}

    # Identify categorical values mentioned in the question.
    categories = _categorical_columns(
        df,
        metric,
    )

    for col in categories:

        value = _extract_category_value(
            df,
            col,
            question,
        )

        if value is not None:
            filters[col] = value

    # Identify periods explicitly mentioned.
    periods = _extract_periods(question)

    time_column = None

    for col in df.columns:

        col_norm = _norm(col)

        if any(
            hint in col_norm.split()
            for hint in TIME_HINTS
        ):
            time_column = col
            break

    # No explicit periods means no targeted period comparison.
    if not periods or time_column is None:

        return [], {
            "filters": filters,
            "periods": periods,
            "time_column": time_column,
        }

    if len(periods) < 2:

        return [], {
            "filters": filters,
            "periods": periods,
            "time_column": time_column,
        }

    # Apply categorical filters.
    filtered = df.copy()

    for col, value in filters.items():

        filtered = filtered[
            filtered[col].astype(str) == str(value)
        ]

    if filtered.empty:

        return [], {
            "filters": filters,
            "periods": periods,
            "time_column": time_column,
        }

    # Normalize date or period column.
    raw_periods = (
        filtered[time_column]
        .astype(str)
        .str.strip()
    )

    parsed_periods = pd.to_datetime(
        raw_periods,
        errors="coerce",
    )

    # For data already in YYYY-MM format,
    # pandas may parse it as the first day of that month.
    normalized_periods = (
        parsed_periods
        .dt.to_period("M")
        .astype(str)
    )

    filtered = filtered.copy()

    filtered["_normalized_period"] = normalized_periods

    filtered = filtered[
        filtered["_normalized_period"].isin(periods)
    ]

    if filtered.empty:

        return [], {
            "filters": filters,
            "periods": periods,
            "time_column": time_column,
        }

    grouped = (
        filtered.groupby("_normalized_period")[metric]
        .sum()
    )

    # Keep the requested period ordering.
    available_periods = [
        period
        for period in periods
        if period in grouped.index
    ]

    if len(available_periods) < 2:

        return [], {
            "filters": filters,
            "periods": periods,
            "time_column": time_column,
        }

    previous_period = available_periods[0]
    current_period = available_periods[1]

    previous_value = _safe_number(
        grouped.loc[previous_period]
    )

    current_value = _safe_number(
        grouped.loc[current_period]
    )

    difference = current_value - previous_value

    percent_change = _pct(
        current_value,
        previous_value,
    )

    filter_description = " and ".join(
        f"{col}={value}"
        for col, value in filters.items()
    )

    if not filter_description:
        filter_description = "All groups"

    targeted_findings.append(
        {
            "dimension": "Targeted period comparison",
            "group": (
                f"{filter_description}: "
                f"{previous_period} to "
                f"{current_period}"
            ),
            "metric_value": round(current_value, 2),
            "comparison_value": round(previous_value, 2),
            "difference_percent": percent_change,
            "explanation": (
                f"For {filter_description}, "
                f"{metric} changed from "
                f"{previous_value:.2f} in "
                f"{previous_period} to "
                f"{current_value:.2f} in "
                f"{current_period}. "
                f"Absolute change: "
                f"{difference:.2f}; "
                f"percentage change: "
                f"{percent_change}%."
            ),
        }
    )

    question_filters = {
        "filters": filters,
        "periods": available_periods,
        "time_column": str(time_column),
        "previous_period": previous_period,
        "current_period": current_period,
        "previous_value": round(previous_value, 2),
        "current_value": round(current_value, 2),
        "absolute_change": round(difference, 2),
        "percentage_change": percent_change,
    }

    return targeted_findings, question_filters


# ---------------------------------------------------------
# CAUSAL LIMITATIONS
# ---------------------------------------------------------

def _causal_limitations(
    df: pd.DataFrame,
    question: str,
) -> list[str]:

    q = _norm(question)

    limitations = []

    causal_terms = (
        "why",
        "cause",
        "caused",
        "reason",
        "driver",
        "because",
    )

    if any(
        term in q
        for term in causal_terms
    ):

        available_columns = [
            _norm(col)
            for col in df.columns
        ]

        driver_terms = (
            "price",
            "discount",
            "promotion",
            "marketing",
            "inventory",
            "stock",
            "customer",
            "competitor",
            "supply",
        )

        has_driver_data = any(
            any(
                term in col
                for term in driver_terms
            )
            for col in available_columns
        )

        if not has_driver_data:

            limitations.append(
                "The dataset confirms the measured change "
                "but does not contain operational driver "
                "fields such as pricing, promotions, "
                "inventory, marketing, customer behavior, "
                "or competitor activity. Therefore, the "
                "root cause cannot be established from "
                "this data alone."
            )

    return limitations


# ---------------------------------------------------------
# DUPLICATE FINDING REMOVAL
# ---------------------------------------------------------

def _deduplicate_findings(
    findings: list[dict],
) -> list[dict]:

    unique_findings = []

    seen_findings = set()

    for finding in findings:

        key = (
            _norm(finding.get("dimension", "")),
            _norm(finding.get("group", "")),
            finding.get("metric_value"),
            finding.get("comparison_value"),
        )

        if key in seen_findings:
            continue

        seen_findings.add(key)

        unique_findings.append(finding)

    return unique_findings


# ---------------------------------------------------------
# DATASET LOADING
# ---------------------------------------------------------

def _load_frame(
    db: Session,
    organization_id: UUID,
    dataset_id: UUID,
    cleaned_dataset_id: UUID | None,
):

    dataset = get_dataset_by_id(
        db,
        organization_id,
        dataset_id,
    )

    if cleaned_dataset_id is None:

        return (
            dataset,
            _read_dataset(
                dataset.file_path,
                UPLOAD_DIR,
            ),
            None,
            "original",
            dataset.original_filename,
        )

    cleaned = db.scalar(
        select(CleanedDataset).where(
            CleanedDataset.id == cleaned_dataset_id,
            CleanedDataset.original_dataset_id == dataset.id,
        )
    )

    if cleaned is None:

        raise HTTPException(
            404,
            "Cleaned dataset not found for this original dataset.",
        )

    return (
        dataset,
        _read_dataset(
            cleaned.file_path,
            CLEANED_DIR,
        ),
        cleaned,
        "cleaned",
        cleaned.stored_filename,
    )


# ---------------------------------------------------------
# CONVERSATION HISTORY CONTEXT
# ---------------------------------------------------------

def _history_context(
    db: Session,
    organization_id: UUID,
    conversation_id: UUID,
):

    rows = db.scalars(
        select(BusinessInsightAnalysis)
        .where(
            BusinessInsightAnalysis.organization_id == organization_id,
            BusinessInsightAnalysis.conversation_id == conversation_id,
        )
        .order_by(
            BusinessInsightAnalysis.created_at.desc()
        )
        .limit(5)
    ).all()

    return [
        {
            "question": row.question,
            "summary": row.summary,
            "evidence": row.analysis_data,
        }
        for row in reversed(rows)
    ]


# ---------------------------------------------------------
# MAIN BUSINESS QUESTION ANALYSIS
# ---------------------------------------------------------

def analyze_business_question(
    db: Session,
    organization_id: UUID,
    dataset_id: UUID,
    question: str,
    cleaned_dataset_id: UUID | None = None,
    conversation_id: UUID | None = None,
    created_by_id: UUID | None = None,
):

    question = question.strip()

    if len(question) < 5:

        raise HTTPException(
            422,
            "Question must contain at least 5 characters.",
        )

    (
        dataset,
        df,
        cleaned,
        version,
        filename,
    ) = _load_frame(
        db,
        organization_id,
        dataset_id,
        cleaned_dataset_id,
    )

    if df.empty:

        raise HTTPException(
            400,
            "The selected dataset contains no rows.",
        )

    metric = _choose_metric(
        df,
        question,
    )

    df[metric] = pd.to_numeric(
        df[metric],
        errors="coerce",
    )

    valid = df.dropna(
        subset=[metric]
    ).copy()

    if valid.empty:

        raise HTTPException(
            400,
            f"No numeric values were found in {metric}.",
        )

    conversation_id = conversation_id or uuid4()

    previous = _history_context(
        db,
        organization_id,
        conversation_id,
    )

    total = _safe_number(
        valid[metric].sum()
    )

    average = _safe_number(
        valid[metric].mean()
    )

    # -----------------------------------------------------
    # 1. Targeted analysis comes first.
    # -----------------------------------------------------

    targeted_findings, question_filters = (
        _targeted_analysis(
            valid,
            metric,
            question,
        )
    )

    findings = list(targeted_findings)

    # -----------------------------------------------------
    # 2. Generate general dimension findings.
    # -----------------------------------------------------

    categories = _categorical_columns(
        valid,
        metric,
    )

    for col in categories:

        findings.extend(
            _dimension_findings(
                valid,
                metric,
                col,
            )
        )

    # -----------------------------------------------------
    # 3. Detect usable time columns.
    # -----------------------------------------------------

    time_columns = []

    for col in valid.columns:

        if any(
            hint in _norm(col).split()
            for hint in TIME_HINTS
        ):

            parsed = pd.to_datetime(
                valid[col],
                errors="coerce",
            )

            if parsed.notna().sum() >= 2:
                time_columns.append(col)

    # When targeted period comparison succeeded,
    # do not add general period comparisons that may
    # repeat the same result and confuse the answer.
    if not targeted_findings:

        for col in time_columns:

            findings.extend(
                _time_findings(
                    valid,
                    metric,
                    col,
                )
            )

    # -----------------------------------------------------
    # 4. Remove duplicates and limit result count.
    # -----------------------------------------------------

    findings = _deduplicate_findings(findings)

    findings = findings[:24]

    # -----------------------------------------------------
    # 5. Identify limitations.
    # -----------------------------------------------------

    limitations = _causal_limitations(
        valid,
        question,
    )

    q = _norm(question)

    if any(
        term in q
        for term in (
            "region",
            "regional",
            "territory",
            "geograph",
        )
    ):

        region_cols = [
            c
            for c in valid.columns
            if any(
                x in _norm(c)
                for x in (
                    "region",
                    "territory",
                    "country",
                    "state",
                )
            )
        ]

        if not region_cols or all(
            valid[c].nunique(dropna=True) < 2
            for c in region_cols
        ):

            limitations.append(
                "Regional comparison is not possible: "
                "the selected data has no regional field "
                "with at least two distinct values."
            )

    if any(
        term in q
        for term in (
            "decline",
            "decrease",
            "drop",
            "trend",
            "over time",
            "last quarter",
        )
    ) and not time_columns:

        limitations.append(
            "A time-based decline or trend cannot be "
            "established because no usable date/time "
            "column was detected."
        )

    if not findings:

        limitations.append(
            "The dataset does not contain enough "
            "distinct groups or time periods for "
            "a meaningful comparison."
        )

    # -----------------------------------------------------
    # 6. Build summary and evidence.
    # -----------------------------------------------------

    summary = (
        f"Analyzed {len(valid)} rows using {metric}. "
        f"Total: {total:.2f}; average per row: "
        f"{average:.2f}. Generated "
        f"{len(findings)} evidence-based comparisons."
    )

    evidence = {
        "metric_column": str(metric),
        "aggregation": "sum",
        "rows_analyzed": int(len(valid)),
        "total": round(total, 2),
        "average": round(average, 2),
        "findings": findings,
        "limitations": limitations,
        "available_dimensions": [
            str(c)
            for c in categories
        ],
        "time_columns": [
            str(c)
            for c in time_columns
        ],
        "question_filters": question_filters,
    }

    # -----------------------------------------------------
    # 7. Gemini explains calculated evidence.
    # -----------------------------------------------------

    explanation = explain_findings(
        question,
        evidence,
        previous,
    )

    if explanation is None:

        explanation = (
            "The numerical analysis is available above. "
            "AI interpretation is currently unavailable; "
            "verify the patterns with business context. "
            "No causal conclusion should be drawn from "
            "these comparisons alone."
        )

    # -----------------------------------------------------
    # 8. Recommendations.
    # -----------------------------------------------------

    recommendations = [
        "Investigate the groups or periods with the largest measured differences.",
        "Compare the pattern with pricing, promotions, inventory, and customer mix if those fields are available.",
        "Validate any proposed explanation with operational evidence before treating it as a cause.",
    ]

    # -----------------------------------------------------
    # 9. Chart data.
    # -----------------------------------------------------

    chart_data = [
        {
            "label": (
                f"{f['dimension']}: {f['group']}"
            ),
            "value": f["metric_value"],
            "group": f["group"],
            "dimension": f["dimension"],
        }
        for f in findings
    ]

    # -----------------------------------------------------
    # 10. API response.
    # -----------------------------------------------------

    result = {
        "conversation_id": conversation_id,
        "question": question,
        "dataset_id": dataset.id,
        "analysed_dataset_id": (
            cleaned.id
            if cleaned
            else dataset.id
        ),
        "filename": filename,
        "selected_version": version,
        "metric_column": str(metric),
        "aggregation": "sum",
        "rows_analyzed": int(len(valid)),
        "summary": summary,
        "findings": findings,
        "recommendations": recommendations,
        "chart_data": chart_data,
        "limitations": limitations,
        "gemini_explanation": explanation,
        "ai_available": bool(
            explanation
            and settings_api_key_present()
        ),
    }

    # -----------------------------------------------------
    # 11. Save analysis history.
    # -----------------------------------------------------

    record = BusinessInsightAnalysis(
        organization_id=organization_id,
        dataset_id=dataset.id,
        cleaned_dataset_id=(
            cleaned.id
            if cleaned
            else None
        ),
        created_by_id=created_by_id,
        conversation_id=conversation_id,
        question=question,
        selected_version=version,
        summary=summary,
        analysis_data={
            "metric_column": str(metric),
            "aggregation": "sum",
            "rows_analyzed": int(len(valid)),
            "findings": findings,
            "recommendations": recommendations,
            "chart_data": chart_data,
            "limitations": limitations,
            "total": round(total, 2),
            "average": round(average, 2),
            "question_filters": question_filters,
        },
        gemini_explanation=explanation,
    )

    db.add(record)

    db.commit()

    db.refresh(record)

    result["analysis_id"] = record.id

    return result


# ---------------------------------------------------------
# GEMINI CONFIGURATION CHECK
# ---------------------------------------------------------

def settings_api_key_present() -> bool:

    from app.core.config import settings

    return bool(
        settings.GEMINI_API_KEY
    )


# ---------------------------------------------------------
# ANALYSIS HISTORY
# ---------------------------------------------------------

def list_analysis_history(
    db: Session,
    organization_id: UUID,
    dataset_id: UUID,
):

    get_dataset_by_id(
        db,
        organization_id,
        dataset_id,
    )

    rows = db.scalars(
        select(BusinessInsightAnalysis)
        .where(
            BusinessInsightAnalysis.organization_id == organization_id,
            BusinessInsightAnalysis.dataset_id == dataset_id,
        )
        .order_by(
            BusinessInsightAnalysis.created_at.desc()
        )
        .limit(100)
    ).all()

    return rows


# ---------------------------------------------------------
# CONVERSATION HISTORY
# ---------------------------------------------------------

def get_analysis_conversation(
    db: Session,
    organization_id: UUID,
    dataset_id: UUID,
    conversation_id: UUID,
):

    get_dataset_by_id(
        db,
        organization_id,
        dataset_id,
    )

    rows = db.scalars(
        select(BusinessInsightAnalysis)
        .where(
            BusinessInsightAnalysis.organization_id == organization_id,
            BusinessInsightAnalysis.dataset_id == dataset_id,
            BusinessInsightAnalysis.conversation_id == conversation_id,
        )
        .order_by(
            BusinessInsightAnalysis.created_at.asc()
        )
    ).all()

    return rows
