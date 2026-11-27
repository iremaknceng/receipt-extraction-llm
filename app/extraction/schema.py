"""Shared output schema for both pipelines. Owner: (4)

Draft based on the team plan: merchant, date (YYYY-MM-DD), address, total (123.50).
(4) finalises this; (2) and (3) must return exactly this model.
"""
import datetime as dt
from typing import Optional

from pydantic import BaseModel, Field


class Receipt(BaseModel):
    merchant: Optional[str] = Field(None, description="Store / company name")
    date: Optional[dt.date] = Field(None, description="Receipt date, YYYY-MM-DD")
    address: Optional[str] = Field(None, description="Store address")
    total: Optional[float] = Field(None, description="Total amount, e.g. 123.50")
