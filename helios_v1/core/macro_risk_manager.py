from typing import List, Dict

from helios_v1.core.data_sources import DataSource
from helios_v1 import config

# For the MVP, we will use a simplified VIX threshold instead of term structure analysis.
VIX_THRESHOLD = 30.0

def get_macro_risk_factor(data_source: DataSource) -> float:
    """
    Determines the macro risk factor based on VIX levels.

    Returns:
        A float (e.g., 0.5 or 1.0) to be used as a multiplier for position sizing.
    """
    print("--- Assessing Macro Risk ---")
    try:
        # In a real system, this would fetch multiple indices.
        index_levels = data_source.get_index_levels(['VIX'])
        vix_level = index_levels.get('VIX')

        if vix_level is None:
            print("Could not retrieve VIX level. Defaulting to normal risk.")
            return 1.0

        print(f"Current VIX level: {vix_level:.2f}")
        if vix_level > VIX_THRESHOLD:
            print(f"VIX is above {VIX_THRESHOLD}. Applying risk reduction factor.")
            return config.MACRO_RISK_ON_POSITION_SIZING_FACTOR
        else:
            print("VIX is within acceptable range. No risk reduction.")
            return 1.0

    except Exception as e:
        print(f"Error fetching macro index levels: {repr(e)}. Defaulting to normal risk.")
        return 1.0
