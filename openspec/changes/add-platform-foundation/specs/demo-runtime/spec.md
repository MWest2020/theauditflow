# demo-runtime

## REMOVED Requirements

### Requirement: Shared demo login

**Reason**: One shared password gives no record of who acted and cannot separate workspaces.

**Migration**: Sign in through OIDC (`workspace-access`: Sign-in through OIDC). Scripts replace the
operator bearer token with an API token (`workspace-access`: Scoped API tokens).
