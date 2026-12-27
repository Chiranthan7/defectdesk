"""The car areas for the fourth dropdown. Owners and recalls name parts differently, so we group them."""

import re

AREAS = {
    "Airbags and seat belts": r"AIR BAG|SEAT BELT",
    "Brakes": r"BRAKE|STABILITY|TRACTION",
    "Doors, body and structure": r"STRUCTURE|LATCH",
    "Driver assistance": r"COLLISION|LANE|SPEED CONTROL",
    "Electrical system and software": r"ELECTRICAL|COMMUNICATION",
    "Engine": r"ENGINE",
    "Fuel system": r"FUEL|PROPULSION",
    "Lights": r"LIGHTING",
    "Seats": r"^SEATS",
    "Steering": r"STEERING",
    "Suspension": r"SUSPENSION",
    "Tires and wheels": r"TIRE|WHEEL",
    "Transmission and drive": r"POWER TRAIN",
    "Windows, wipers and camera": r"VISIBILITY|BACK OVER",
}


def areas_of(parts):
    """'SUSPENSION:REAR:SPRINGS | WHEELS' -> {'Suspension', 'Tires and wheels'}"""
    main_parts = [part.split(":")[0].strip() for part in (parts or "").split("|")]
    return {name for name, pattern in AREAS.items() for part in main_parts if re.search(pattern, part)}