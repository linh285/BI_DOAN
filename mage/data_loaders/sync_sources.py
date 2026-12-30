import os

from sync_months import sync_months

if "data_loader" not in globals():
    from mage_ai.data_preparation.decorators import data_loader


@data_loader
def sync_sources(**kwargs):
    start = os.getenv("TLC_START_MONTH", "").strip()
    if not start:
        print("Set TLC_START_MONTH to enable synchronization on a full warehouse")
        return []
    return sync_months(start)
