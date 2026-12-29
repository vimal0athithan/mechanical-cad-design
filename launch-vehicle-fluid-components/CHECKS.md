# Geometry and flow-path checks

Run `python scripts/build.py` to reproduce.

| Assembly | Bodies | Valid solids | Overlaps | Unconnected |
|---|---|---|---|---|
| GN2 pressurant check valve | 5 | yes | none | none |
| Fuel flow-orifice union | 5 | yes | none | none |
| In-line propellant filter | 6 | yes | none | none |
| Cryogenic line flange joint | 35 | yes | none | none |
| Pneumatic pusher actuator | 6 | yes | none | none |

| Assembly | Flow / leak test | Result |
|---|---|---|
| check valve | closed on seat: inlet separated from outlet | pass |
| check valve | poppet lifted 2 mm: inlet reaches outlet | pass |
| check valve | O-ring fitted: no external leak | pass |
| check valve | O-ring removed: external leak appears | pass |
| orifice union | inlet reaches outlet | pass |
| orifice union | orifice plugged: no bypass | pass |
| orifice union | O-rings fitted: no external leak | pass |
| orifice union | O-rings removed: external leak appears | pass |
| filter | flow path open (mesh treated as porous) | pass |
| filter | mesh blocked: no bypass around element | pass |
| filter | O-rings fitted: no external leak | pass |
| filter | cap O-ring removed: external leak appears | pass |
| flange joint | seal fitted: no external leak | pass |
| flange joint | seal removed: external leak appears | pass |
| pusher | piston seal fitted: pressure side separated from vent | pass |
| pusher | piston seal removed: leak to vent appears | pass |
| pusher | stroke 0 mm: no interference | pass |
| pusher | stroke 22 mm: no interference | pass |
| pusher | stroke 44 mm: no interference | pass |

These are geometric checks. They do not replace proof, leak or flow testing of hardware.
