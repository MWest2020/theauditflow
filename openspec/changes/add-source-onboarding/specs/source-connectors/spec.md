# source-connectors

## REMOVED Requirements

### Requirement: Connector settings come from the operator

**Reason**: Customers connect their own sources.

**Migration**: Sources created through the API store settings per workspace and credentials through
the secrets port; every request to a customer-supplied host passes the outbound guard
(`outbound-guard`). Operator-configured sources remain for the demo workspace.
