"""Ordered list of kuciv web/data/*.json builders."""

from __future__ import annotations

from . import (
    catalog,
    citizens_and_districts,
    layers_data,
    lenses_and_counties,
    nation_states_cities,
    science_and_society,
    world,
)

BUILDERS = [
    ("world", world.build),
    ("nation_states_cities", nation_states_cities.build),
    ("citizens_and_districts", citizens_and_districts.build),
    ("layers_data", layers_data.build),
    ("lenses_and_counties", lenses_and_counties.build),
    ("science_and_society", science_and_society.build),
    ("catalog", catalog.build),
]
