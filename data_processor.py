import pandas as pd

top_tags = pd.read_csv("data/snapshots.csv")

top_tags["event_tags"] = top_tags["event_tags"].str.split(",")
top_tags = top_tags.explode("event_tags")
top_tags["event_tags"] = top_tags["event_tags"].str.strip()
top_tags = top_tags.rename(columns={"event_tags": "tag"})
top_tags = (top_tags.groupby("tag", as_index=False)
          .agg(
              tag_number=("tag", "count"),
              max_profit=("profit", "max"),
              avg_profit=("profit", "mean"),
              max_apr=("apr", "max"),
              avg_apr=("apr", "mean")
          )
          .sort_values(by="tag_number", ascending=False)
          )

cols_to_round = ["max_profit", "avg_profit", "max_apr", "avg_apr"]
top_tags[cols_to_round] = top_tags[cols_to_round].round(2)

top_tags.to_csv("data/top_tags.csv", index=False, encoding="utf-8")

top_events = pd.read_csv("data/snapshots.csv")

top_events = (top_events.sort_values(by="apr", ascending=False)
              .iloc[:10]
              .loc[:, ["slug", "liquidity", "timestamp", "endDate", "profit", "apr", "link"]]
              )

start_dt = pd.to_datetime(top_events["timestamp"], utc=True)
end_dt = pd.to_datetime(top_events["endDate"], utc=True)

top_events["timestamp"] = (end_dt - start_dt).dt.total_seconds()/86400
top_events = top_events.drop(columns=["endDate"]).rename(columns={"timestamp": "days_left"})

cols_to_round = ["liquidity", "profit", "apr", "days_left"]
top_events[cols_to_round] = top_events[cols_to_round].round(2)

top_events.to_csv("data/top_events.csv", index=False, encoding="utf-8")