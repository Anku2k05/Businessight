import pandas as pd
from fastapi import HTTPException

from app.models.cleaning_recommendation import CleaningRecommendation


def apply_cleaning_recommendations(
    df: pd.DataFrame,
    recommendations: list[CleaningRecommendation],
):
    applied_recommendations = []

    for recommendation in recommendations:

        if recommendation.status != "approved":
            continue

        action = recommendation.action
        column = recommendation.column_name

        # Fill missing numeric values using median
        if action == "fill_missing_median":
            if column not in df.columns:
                raise HTTPException(
                    status_code=400,
                    detail=f"Column '{column}' not found.",
                )

            median_value = df[column].median()

            if pd.isna(median_value):
                raise HTTPException(
                    status_code=400,
                    detail=f"Cannot calculate median for '{column}'.",
                )

            df[column] = df[column].fillna(median_value)

        # Fill missing categorical values using mode
        elif action == "fill_missing_mode":
            if column not in df.columns:
                raise HTTPException(
                    status_code=400,
                    detail=f"Column '{column}' not found.",
                )

            modes = df[column].mode(dropna=True)

            if modes.empty:
                raise HTTPException(
                    status_code=400,
                    detail=f"Cannot calculate mode for '{column}'.",
                )

            df[column] = df[column].fillna(modes.iloc[0])

        # Remove duplicate rows
        elif action == "remove_duplicate_rows":
            df = df.drop_duplicates(keep="first")

        # Review-only recommendations are not executed
        elif action in ("review_constant_column", "review_data_type"):
            continue

        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported cleaning action: {action}",
            )

        applied_recommendations.append(recommendation)

    return df, applied_recommendations