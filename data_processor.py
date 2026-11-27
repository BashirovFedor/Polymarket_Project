import pandas as pd
# import matplotlib.pyplot as plt

AllData = pd.read_csv("data/snapshots.csv")
top_id = (AllData.groupby("id", as_index=False)
          .agg(
              event_number=("id", "count"),
              slug=("slug", )
              ))

top_id.to_csv("data/top_id.csv", index=False, encoding="utf-8")