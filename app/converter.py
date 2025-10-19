# app/converter.py
import json
from typing import Any, Dict, List, Union
import pandas as pd
import io
import logging
from app import converter


logger = logging.getLogger(__name__)

def flatten_json(y: Union[Dict[str, Any], List[Any]], parent_key: str = '', sep: str = '.') -> Dict[str, Any]:
   
    out = {}

    if isinstance(y, dict):
        for k, v in y.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, (dict, list)):
                out.update(flatten_json(v, new_key, sep=sep))
            else:
                out[new_key] = v
    elif isinstance(y, list):
        # If it's a list of primitives, store the list as-is
        if all(not isinstance(item, (dict, list)) for item in y):
            out[parent_key] = y
        else:
            # lists with dicts or nested structures, index them
            for idx, item in enumerate(y):
                new_key = f"{parent_key}{sep}{idx}" if parent_key else str(idx)
                if isinstance(item, (dict, list)):
                    out.update(flatten_json(item, new_key, sep=sep))
                else:
                    out[new_key] = item
    else:
        out[parent_key] = y

    return out

def json_to_csv_inmemory(file_like, encoding='utf-8') -> (io.StringIO, int):
    
    try:
        # read bytes -> str
        raw_bytes = file_like.read()
        if isinstance(raw_bytes, bytes):
            text = raw_bytes.decode(encoding)
        else:
            text = str(raw_bytes)

        # parse
        parsed = json.loads(text)
    except json.JSONDecodeError as e:
        logger.exception('Malformed JSON encountered during parsing')
        raise

    rows = []
    if isinstance(parsed, list):
        # root list: each element may be dict/primitives
        for item in parsed:
            if isinstance(item, dict):
                rows.append(flatten_json(item))
            else:
                # primitive - wrap into a dict column 'value'
                rows.append({'value': item})
    elif isinstance(parsed, dict):
        rows.append(flatten_json(parsed))
    else:
        # primitive root
        rows.append({'value': parsed})

    # creating Dataframe
    df = pd.DataFrame(rows)

    # convert to CSV in-memory
    output = io.StringIO()
    df.to_csv(output, index=False)
    output.seek(0)

    return output, len(df)
