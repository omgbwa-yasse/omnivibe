"""Add-on freight_customs_edi — a customs declaration of module 93 sent to Sydonia (ASYCUDA World) or the GUCE.

1. `send`: the draft declaration becomes an XML message (layout of the ASYCUDA World SAD: office, regime,
   declarant, consignee, transport, one item per HS line), sent to the customs system; the registration
   number it gives back lodges the declaration (transition « lodge »).
2. `refresh` (every 15 minutes, or from the screen) reads where the declaration stands at customs:
   registered → assessed (the customs' liquidated amount, compared with Omni's) → released (bon à
   enlever), or rejected with its reason. Each step is noted on the shipment's tracking.
"""
