# Data loader: Framework runs this at build time and caches its stdout as panel.parquet.
# It runs from explore/observable/, so the derived panel is two levels up.
cat ../../data/derived/panel.parquet
