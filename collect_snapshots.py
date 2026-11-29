import requests
import json
import os
import pandas as pd
from datetime import datetime as dt, timezone, timedelta

url = "https://gamma-api.polymarket.com/events"
date_now = dt.now(timezone.utc)
max_date = (date_now + timedelta(days=60)).strftime("%Y-%m-%dT%H:%M:%SZ")

params = {
    "limit": 100,
    "active": True,
    "closed": False,
    "negRisk": True,
    "order": "liquidity",
    "ascending": False,
    "end_date_max": max_date,
    "offset": 0
}

event_list = []
enough_liquidity = True
event_count = 0
rows = []
while enough_liquidity and params["offset"] <= 1000:
    response = requests.get(url, params=params)

    if response.status_code != 200:
        print(f"Ошибка! {response.status_code}: {response.text}")
        break

    else:
        data = response.json()
        
        if not data:
            break

        for event in data:
            if (event.get("liquidity") or 0) < 1000:
                enough_liquidity = False
                break

            if not event.get("endDate"):
                continue

            event_tags = [tag["slug"] for tag in (event.get("tags") or []) if isinstance(tag, dict) and tag.get("slug")]
            if "sports" in event_tags and "games" in event_tags:
                continue

            sum_no = 0
            valid_market_number = 0
            row = {}
            profit, apr = 0, 0
            for market in event["markets"]:
                
                if any([not market.get("acceptingOrders"), market.get("umaResolutionStatus"), not market.get("negRisk")]):
                    continue

                raw_prices = market.get("outcomePrices")
                if not raw_prices:
                    continue

                prices = json.loads(raw_prices)
                if not prices:
                    continue

                if any(
                    [(market.get("liquidityNum") or 0) < 1000,
                    (market.get("spread") or 1)  > 0.03,
                    (market.get("bestBid") or 0) < 0.001]
                ):
                    break

                sum_no += 1 - market["bestBid"]
                valid_market_number += 1
            else:
                
                event_count += 1
                if sum_no < valid_market_number - 1:
                    profit = (valid_market_number - 1 - sum_no) / sum_no * 100

                    apr = profit / ((dt.fromisoformat(event["endDate"]) - date_now).total_seconds() / 86400) * 365
                    row = ({
                        "timestamp": date_now.strftime("%Y-%m-%d %H:%M:%S"),
                        "slug": event["slug"],
                        "event_id": event["id"],
                        "event_tags": ", ".join(event_tags),
                        "liquidity": event["liquidity"],
                        "endDate": event["endDate"],
                        "sum_no": sum_no,
                        "dif_to_threshold": valid_market_number - sum_no,
                        "profit": profit,
                        "apr": apr,
                        "link": f"https://polymarket.com/event/{event['slug']}"
                        })
                    rows.append(row)
                    
                    if apr >= 20:
                        event_list.append([event["slug"], apr])                             
                
    params["offset"] += 100

event_list.sort(key=lambda x: (x[1], x[0]), reverse=True)
print(*(f"https://polymarket.com/event/{slug} | APR: {apr:.2f}%" for slug, apr in event_list), sep='\n')

os.makedirs("data", exist_ok=True)
csv_path = "data/snapshots.csv"

new_df = pd.DataFrame(rows)

try:
    existing_df = pd.read_csv(csv_path)
    combined_df = pd.concat([existing_df, new_df], ignore_index=True)
except FileNotFoundError:
    combined_df = new_df

if combined_df.empty:
    print("Арбитраж в negRisk-событиях не найден")
else:
    combined_df["event_id"] = combined_df["event_id"].astype("int64")
    combined_df = combined_df.drop_duplicates(subset="event_id", keep="last")
    combined_df.to_csv(csv_path, index=False, encoding="utf-8")