"""Add-on workflows_connectors — automations of module 16 that talk to outside services.

- In (`InboundHook`): an outside service posts to a private address; Omni publishes the event
  `workflows_connectors.received` (with the hook's code and the posted fields) that the triggers of
  module 16 can react to, and can start a circuit directly.
- Out (`OutboundAction`): when an event of Omni meets its conditions (same engine as the triggers), a
  message built from a template is sent to a service: Slack, Microsoft Teams, Google Chat or any HTTPS
  API, signed when a secret is set, with retries. The outgoing calls use module 7's SSRF-safe sender.
Module 7's webhooks (every event, fixed format) stay the tool for integrators; these are for automations.
"""
