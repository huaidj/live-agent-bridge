---
name: huaidj-splice-in-live
description: Inspect Ableton Live’s Splice integration and find existing local Splice samples by filename, BPM or key. Use for Splice in Live, 本地采样查找 or choosing between downloaded sounds and online catalog search.
---

# Splice in Live

Use the two read-only tools in LiveAgentBridge or the smaller SpliceInLive server. A terminal can use `splice-in-live` from the same installation. See the [tool index](references/tools.md) and `splice-in-live describe splice_search` for the active schema.

1. Run `splice-in-live call splice_status`. Check the plugin, Live destination and discovered folders separately. Local files and log hints do not establish plan, credit balance or a current login.
2. Run `splice-in-live call splice_search --args '{"query":"kick","limit":5}'`. Use the same arguments with the MCP tool. BPM, key and loop flags are filename hints. A zero count describes the folders searched. If needed, set `SPLICE_SAMPLE_DIRS` to explicit absolute Splice-only directories, separated by the OS path separator.
3. Show the selected results before any import. If the user requests a Live edit, use an available Live bridge to check the target and re-read it afterwards. The small server cannot change a Set, play sounds or buy samples.

For online catalog searches use a separately authorized [official Splice MCP](https://support.splice.com/en/articles/14442749-getting-started-with-the-splice-mcp-server-beta). Keep credentials in the host. Confirm the exact samples and credit cost before any purchase or download. Do not post a public share link without explicit permission.
