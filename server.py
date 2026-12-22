import os
from fastmcp import FastMCP
from fastmcp.server.auth.providers.descope import DescopeProvider
from fastmcp.server.dependencies import get_access_token
from descope import DescopeClient
from descope_mcp import validate_token, require_scopes
from starlette.requests import Request
from starlette.responses import JSONResponse

config_url = os.environ["DESCOPE_CONFIG_URL"]
base_url = (os.environ.get("RENDER_EXTERNAL_URL") or os.environ["SERVER_URL"]).rstrip("/")

auth = DescopeProvider(
    config_url=config_url,
    base_url=base_url,
    scopes_supported=["mcp:greet"],
)

descope_client = DescopeClient(
    project_id=auth.project_id,
    base_url=auth.descope_base_url,
)

mcp = FastMCP("descope-render", auth=auth)


@mcp.tool()
def hello() -> str:
    """Say hello — requires the mcp:greet scope."""
    access_token = get_access_token()
    if access_token is None:
        raise ValueError("Authentication required")

    claims = validate_token(
        access_token.token,
        descope_client=descope_client,
        audience=f"{base_url}/mcp",
    )
    # Temporary diagnostics for the isolated evaluation; never log the bearer token.
    for name, token_claims in (("SDK", claims), ("FastMCP", access_token.claims)):
        scope_claims = {}
        for field in ("scope", "scopes", "scp", "permissions"):
            value = token_claims.get(field)
            items = value.split() if isinstance(value, str) else value if isinstance(value, list) else []
            scope_claims[field] = (type(value).__name__, "mcp:greet" in items)
        print(
            f"OAuth evaluation {name} fields={scope_claims} "
            f"iat={token_claims.get('iat')} exp={token_claims.get('exp')}",
            flush=True,
        )

    require_scopes(claims, ["mcp:greet"])
    print(f"Validated greeting token iat={claims.get('iat')} exp={claims.get('exp')}", flush=True)
    return "Hello, world!"


# Custom route for Render's health checks.
@mcp.custom_route("/health", methods=["GET"])
async def health(_request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok"})


if __name__ == "__main__":
    mcp.run(transport="http")
