from typing import Dict, Optional

def transformargs():
    """Returns a list of arguments that must be passed to transform.
    Using this construction ensures a transformation function only receives
    the data it must transform and nothing else.
    """
    return ['vaccination_number_3_booster', 'vaccination_booster']


def transform(vaccination_number_3_booster, vaccination_booster) -> Dict[str, Optional[int]]:
    """vaccination_number_3_booster is a legacy field, if vaccination_booster holds a value it takes precedence.
    """
    return {
        'booster': vaccination_booster or vaccination_number_3_booster or None
    }
