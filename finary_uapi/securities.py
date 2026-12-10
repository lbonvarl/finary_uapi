import json
import logging
from typing import Any

from ._types import JSON, Session
from .constants import API_ROOT
from .utils import request_json
from rapidfuzz import fuzz


def get_securities(session: Session, query: str) -> JSON:
    url = f"{API_ROOT}/securities/autocomplete"
    params = {}
    if query:
        params["query"] = query
    return request_json(session, "GET", url, params=params)


def guess_security(session: Session, security: dict[str, Any]) -> JSON:
    ratio_cut = 45
    result = get_securities(session, security["isin_code"])
    finary_security = {}
    if len(result["result"]) == 0:
        logging.info(
            f"#### Cannot find [{security['isin_code']}] : [{security['description']}]  --- no result"
        )
    elif len(result["result"]) == 1:
        # probably ok, check description
        if security["description"]:
            partial_ratio = fuzz.partial_ratio(
                security["description"].lower(),
                f'{result["result"][0]["symbol"].lower()} {result["result"][0]["name"].lower()}',
            )
        else:
            partial_ratio = (
                100  # no description but one result only, consider it found.
            )
        if partial_ratio > ratio_cut:
            logging.info(
                f"!!! FOUND [{security['isin_code']}] : [{security['description']}] / [{result['result'][0]['name']}]  --- {partial_ratio}%"  # noqa
            )
            finary_security = result["result"][0]
        else:
            logging.info(
                f"###### Cannot find [{security['isin_code']}] : [{security['description']}] / [{result['result'][0]['name']}]  --- ratio too low {partial_ratio}%"  # noqa
            )
    elif result["result"][0]["symbol"] == security["isin_code"]:
        logging.info(
            f"!!!!! FOUND [{security['isin_code']}] : [{security['description']}] / [{result['result'][0]['name']}]"
        )
        finary_security = result["result"][0]
    else:
        candidate_finary_security = {}
        for r in result["result"]:
            if security["currency"] == r["currency"]["code"]:
                candidate_finary_security = r
                break
        if candidate_finary_security:
            if security["description"]:
                partial_ratio = fuzz.partial_ratio(
                    security["description"].lower(),
                    f'{candidate_finary_security["symbol"].lower()} {candidate_finary_security["name"].lower()}',
                )
            else:
                partial_ratio = 100  # match the code and the currency, no description, consider it found.

            if partial_ratio > ratio_cut:
                logging.info(
                    f"!!! FOUND [{security['isin_code']}] : [{security['description']}] / [{candidate_finary_security['name']}]  --- {partial_ratio}% {security['currency']}"  # noqa
                )
                finary_security = candidate_finary_security
            else:
                logging.info(
                    f"###### Cannot find [{security['isin_code']}] : [{security['description']}] / [{candidate_finary_security['name']}]  --- ratio too low {partial_ratio}% despite matching currency"  # noqa
                )
        else:
            logging.info(
                f"######## Cannot find [{security['isin_code']}] : [{security['description']}]  --- more than 1 and isin_code nor currency doesn't match"  # noqa
            )
    logging.debug(json.dumps(result, indent=4))
    return finary_security
