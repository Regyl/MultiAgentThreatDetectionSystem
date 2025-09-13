from typing import List, Dict

import pandas as pd


def load_cert_data(xlsx_path: str) -> List[Dict]:
    """Читает XLSX и возвращает список словарей с нормализованными ключами"""
    df = pd.read_excel(xlsx_path, dtype=str).fillna("")
    return df.to_dict(orient="records")
