"""MCP registration for the unified ``cern_search`` tool.

No ``from __future__ import annotations``: the ``sources`` enum is built per
server from the sources the user enabled (opt-in sources only once opted in),
so the annotation must be evaluated where it is defined.
"""

from typing import Annotated, Literal

from mcp.server.mcpserver import MCPServer
from pydantic import Field

from cmsmcp.adapters.search import available_sources, unified_search
from cmsmcp.auth.service import AuthService
from cmsmcp.config.settings import Settings
from cmsmcp.contracts.results import ToolEnvelope
from cmsmcp.net.client import SafeHttpClient
from cmsmcp.policy import Policy
from cmsmcp.tools.common import guarded


def register_search_tools(
    server: MCPServer,
    settings: Settings,
    auth: AuthService,
    http: SafeHttpClient,
    policy: Policy,
) -> None:
    """Register ``cern_search``."""
    available = available_sources(settings)
    source_name = Literal[tuple(s.name for s in available)]  # type: ignore[valid-type]
    defaults = ", ".join(s.name for s in available if s.default)
    guide = "; ".join(f"{s.name}={s.guide}" for s in available)

    @server.tool(
        name="cern_search",
        description=(
            "Search several CERN/CMS sources in parallel in one call; returns one short "
            "merged list ([source] title — url (date) + snippet), `limit` hits per source. "
            "Pass `sources` chosen from the question (cheapest); omit them only when you "
            f"cannot tell where the answer lives (defaults: {defaults}). "
            "Iterate with other keywords or sources if results are thin, then open hits "
            f"with the source's own tools. Sources: {guide}. Short keyword queries "
            "(2-5 words) work best."
        ),
    )
    async def cern_search(
        query: str,
        sources: Annotated[
            list[source_name] | None,
            Field(description="Subset to search; omit for the defaults."),
        ] = None,
        limit: Annotated[int, Field(ge=1, le=20, description="Hits per source.")] = 5,
    ) -> ToolEnvelope:
        """Unified multi-source search."""
        return await guarded(
            auth,
            lambda: unified_search(
                http, settings, policy, query=query, sources=list(sources or []), limit=limit
            ),
        )
