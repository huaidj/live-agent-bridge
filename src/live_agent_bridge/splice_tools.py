"""Share a read-only Splice profile between the full bridge and a small stdio server."""

import asyncio
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from . import __version__, cli_tools, splice

READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


def register(mcp: FastMCP):
    @mcp.tool(annotations=READ)
    async def splice_status() -> dict:
        """Inspect installed Splice-in-Live files and sample roots. Local log hints cannot establish plan or credits."""
        return await asyncio.to_thread(splice.status)

    @mcp.tool(annotations=READ)
    async def splice_search(
        query: Annotated[str, Field(max_length=250)] = "",
        bpm: Annotated[float | None, Field(ge=40, le=300)] = None,
        bpm_tolerance: Annotated[float, Field(ge=0, le=30)] = 3.0,
        key: Annotated[str | None, Field(max_length=32)] = None,
        loop: bool | None = None,
        limit: Annotated[int, Field(ge=1, le=100)] = 20,
        offset: Annotated[int, Field(ge=0)] = 0,
    ) -> dict:
        """Search local Splice downloads by path words and filename hints. No catalog, credits, playback or edits."""
        return await asyncio.to_thread(splice.search, query, bpm, bpm_tolerance, key, loop, limit, offset)


def standalone():
    mcp = FastMCP("Splice in Live (local)", instructions="Read-only local discovery. No online account access.")
    register(mcp)
    return mcp


def main(argv=None):
    parser = cli_tools.ToolParser(prog="splice-in-live", description="Local Splice tools. No arguments starts MCP.")
    parser.add_argument("--version", action="version", version=__version__)
    cli_tools.add_commands(parser.add_subparsers(dest="cmd"))
    args = parser.parse_args(argv)
    mcp = standalone()
    if args.cmd is None:
        mcp.run(transport="stdio")
        return 0
    return asyncio.run(cli_tools.run(args, mcp=mcp))


if __name__ == "__main__":
    raise SystemExit(main())
