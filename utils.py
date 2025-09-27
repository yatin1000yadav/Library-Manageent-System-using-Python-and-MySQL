import datetime as dt
from typing import Optional, Union


def to_date_str(value: Optional[Union[dt.date, dt.datetime, str]]) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, (dt.date, dt.datetime)):
        return value.strftime("%Y-%m-%d")
    try:
        s = str(value)
        return s[:10]
    except Exception:
        return None


def today_str() -> str:
    return dt.date.today().strftime("%Y-%m-%d") 
