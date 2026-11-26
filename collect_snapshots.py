import requests
import json
import os
import pandas as pd
from datetime import datetime, timezone, timedelta

url = "https://gamma-api.polymarket.com/events"
date_now = datetime.now(timezone.utc)
max_date = (date_now + timedelta(days=60)).strftime("%Y-%m-%dT%H:%M:%SZ")

params = {
    "limit": 100,
    "active": True,
    "closed": False,
    "negRisk": True,
    "order": "liquidity",
    "ascending": False,
    "exclude_tag_id": 1,
    "end_date_max": max_date,
    "offset": 0
}

event_list = []
enough_liquidity = True
max_profit = 0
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
                row = {
                    "timestamp": date_now.strftime("%Y-%m-%d %H:%M:%S"),
                    "slug": event["slug"],
                    "liquidity": event["liquidity"],
                    "endDate": event["endDate"],
                    "tag_id": event.get("tag_id", "no_tag"),
                    "sum_no": sum_no,
                    "dif_to_threshold": valid_market_number - sum_no
                }
                append_ok = "No"

                event_count += 1
                if sum_no < valid_market_number - 1:
                    profit = (valid_market_number - 1 - sum_no) / sum_no * 100
                    if profit > max_profit:
                        max_profit = profit
                    apr = profit / ((datetime.fromisoformat(event["endDate"]) - date_now).total_seconds() / 86400) * 365
                    if apr >= 20:
                        event_list.append([event["slug"], apr])
                        append_ok = "Yes"
                row.update({
                    "profit": profit,
                    "apr": apr,
                    "append": append_ok,
                    "link": f"https://polymarket.com/event/{event['slug']}"
                    })
                rows.append(row)
                
                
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

combined_df.to_csv(csv_path, index=False, encoding="utf-8")