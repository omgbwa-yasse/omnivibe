"""Add-on calendar_sync — the personal calendar of module 10 kept in step with Google Calendar or Outlook.

- Each user links their own account (OAuth; the tokens are encrypted with omni.core.secrets).
- Every 10 minutes (or from the screen): the outside changes come in first (Google sync token, Microsoft
  Graph delta), then the Omni events of the personal calendar created or changed since go out. `EventLink`
  pairs the two sides and remembers what was last written, so a change never bounces back.
- A private ICS address (`feed/<token>.ics`) lets any other calendar subscribe to the Omni agenda (read only).
"""
