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
    # descope-mcp 0.1.0 expects a list; Descope issues RFC 9068 scope strings.
    claims["scopes"] = claims.get("scope", "").split()
    require_scopes(claims, ["mcp:greet"])

    # Record only token timing for the isolated OAuth refresh evaluation.
    print(f"Validated greeting token iat={claims.get('iat')} exp={claims.get('exp')}", flush=True)
    return "Hello, world!"


# Custom route for Render's health checks.
@mcp.custom_route("/health", methods=["GET"])
async def health(_request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok"})


if __name__ == "__main__":
    mcp.run(transport="http")
