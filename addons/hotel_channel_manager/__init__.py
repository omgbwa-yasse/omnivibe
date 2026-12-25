"""Add-on hotel_channel_manager — availability and rates out to Booking.com and Expedia, their bookings in.

- Each room type is mapped to its code at the channel manager (`ChannelMapping`), with a markup.
- Out (ARI): the free rooms of each night (module 46 `free_rooms_count`) and the rate are pushed for the next
  days; any reservation, cancellation or departure marks the room type to be pushed again.
- In: new, modified and cancelled bookings are fetched (every 5 minutes, or at once after a webhook, whose
  content is never trusted) and become reservations of module 46 with channel « ota ». A booking that no
  longer fits (overbooking) is kept as « Refusée » for the front desk.
"""
